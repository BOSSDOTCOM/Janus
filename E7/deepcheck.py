"""Post-trial independent D4 decision check. No new search labels for learning."""
import csv,sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,'data')
from reference import chess,key,evaluate
assert __debug__
def ab(board,ply,lo,hi):
    global count
    count+=1
    moves=list(board.legal_moves)
    checked=board.is_check()
    if not moves:return ply-30000 if checked else 0
    if board.halfmove_clock>=100 or board.is_insufficient_material() or board.is_repetition(3):return 0
    if ply==5:return evaluate(board,0)
    if ply==4 and not checked:
        lo=max(lo,evaluate(board,0))
        if lo>=hi:return hi
        moves=[m for m in moves if m.promotion or board.is_capture(m)]
    moves.sort(key=lambda m:(m.promotion or 0,board.piece_type_at(m.to_square) or 0),reverse=True)
    for m in moves:
        board.push(m)
        lo=max(lo,-ab(board,ply+1,-hi,-lo))
        board.pop()
        if lo>=hi:return hi
    return lo
print('arm,group,game,intervened,score,selectedKeys,legal,visits',flush=True)
for arm in (['train'] if '--tail' in sys.argv else ('test','natural','replica')):
    cases=defaultdict(list)
    for r in csv.DictReader(open('evidence/'+arm+'4.csv')):cases[r['game']].append(r)
    for index,line in enumerate(Path('data/'+arm+'.txt').read_text().splitlines()):
        group,game,fen,path=line.split('|')
        records=cases[game]
        if arm=='train':
            if game!='16bf6df995b14fc2':continue
            buy=0
        else:
            buy=next(int(x['buy']) for x in records if x['method']=='axiom')
            if not buy and index>=8:continue
        count=0
        b=chess.Board()
        for token in path.split():b.push_uci(token)
        assert b.fen(en_passant='fen')==fen and not b.is_game_over(claim_draw=True)
        targets={int(x['key']) for x in records}
        v,={int(x['score']) for x in records}
        legal=list(b.legal_moves)
        assert targets<={key(m) for m in legal}
        # Falsify a better alternative, also prove every chosen move reaches v.
        for m in legal:
            b.push(m)
            if key(m) in targets:assert -ab(b,1,-v-1,-v+1)==v,(game,m,v)
            else:assert -ab(b,1,-v-1,-v)<=v,(game,m,v)
            b.pop()
        assert b.fen(en_passant='fen')==fen
        print(arm,group,game,buy,v,'.'.join(map(str,sorted(targets))),len(legal),count,sep=',',flush=True)
