"""Independent finite backups for a witnessed failure and exact labels on every recorded ending PV."""
import zlib
from contexts import View
from evidence20 import *
def readProof(b,raw):
    assert b.is_valid() and b.halfmove_clock<100 and not b.is_repetition(3)
    pcs=b.piece_map()
    if len(pcs)==2 or b.bishops or b.knights:
        assert b.is_insufficient_material()
        return 0
    assert len(pcs)==3
    piece,=set(pcs)-{b.king(True),b.king(False)}
    assert pcs[piece].color
    a=[chess.PAWN,chess.ROOK,chess.QUEEN].index(pcs[piece].piece_type)
    row=2*a+int(b.turn==chess.BLACK)
    v=raw[((row*64+piece)*64+b.king(True))*64+b.king(False)]
    assert v<255
    return v
def replay(b,line,v,role,expected,raw):
    start=b.fen();sign=1;values=[readProof(b,raw)]
    for step in line:
        b.push_uci(step);sign=-sign
        values.append(readProof(b,raw))
    if b.is_game_over(claim_draw=True):
        assert b.is_insufficient_material() or b.is_stalemate()
        score=0
    else:score=v.score(role,b)*sign
    assert score==expected,(start,line,role,score,expected)
    for m in line:b.pop()
    assert b.fen()==start
    return values
def solve(b,d,v,cache,tracked):
    # No pruning, no branch memo. Only share the static answer for an identical input.
    # The complete root and each reply are measured in root coordinates.
    counts=Counter();branch={};trace=[]
    def visit(p,inspect):
        counts[p]+=1
        xs=list(b.legal_moves)
        if not xs:return p-30000 if b.is_check() else 0
        if b.is_insufficient_material() or b.is_repetition(3) or b.halfmove_clock>=100:return 0
        options={}
        if p==d+4 or p>=d and not b.is_check():
            key=(b.kings,b.occupied_co[0],b.pawns,b.rooks,b.queens,b.turn)
            if key not in cache:cache[key]=v.score('Neural',b)
            options['.']=cache[key]
            xs=[] if p==d+4 else [m for m in xs if b.is_capture(m) or m.promotion]
        for mv in xs:
            b.push(mv)
            options[mv.uci()]=-visit(p+1,inspect and p<len(tracked) and tracked[p]==mv.uci())
            b.pop()
        best=max(options.values())
        if inspect:
            selected=tracked[p] if p<len(tracked) else '.'
            assert options[selected]==best
            trace.append([p,selected,best,sorted(k for k,m in options.items() if m==best)])
        if p==0:branch.update(options)
        return best
    value=visit(0,True)
    return dict(branch=branch,total=sum(counts.values()),nodes=list(counts[i] for i in range(max(counts)+1)),value=value,trace=sorted(trace))
def main():
    pin(0);guard(False)
    raw=zlib.decompress((R/'verification/ending/proof.z').read_bytes())
    pairs=obj('verification/ending/pairs.json')['rows']
    play=obj('measurement/ending.json')['history']
    stats=defaultdict(lambda: defaultdict(Counter))
    rows=[];focus=[];v=View();memo={}
    for i,(case,dual) in enumerate(zip(pairs,play,strict=True)):
        for j,(root,network) in enumerate(zip(case['roots'],dual,strict=True)):
            b=chess.Board(root['fen'])
            for role,(last,series) in network.items():
                assert last==series[-1][-1][0] and len(series)==5
                previous=None
                for idx,(d,kind,expected,n,line) in enumerate(series):
                    assert kind=='cp' and d==idx+1 and n>0
                    proof=replay(b,line,v,role,expected,raw)
                    ok=line[0]==root['answer']
                    assert ok==(bool(proof[0])==bool(proof[1]))
                    f=stats[role][str(d)]
                    f.update(lines=1,correct=int(ok),third=int(line[0] not in case['moves']),
                             honored=int(bool(proof[1])==bool(proof[-1])),
                             undone=int(previous is True and not ok),recovered=int(previous is False and ok),
                             lostThenSaved=int(not ok and bool(proof[-1])==bool(proof[0])))
                    previous=ok
                    rows.append([i,j,role,d,proof])
                    if i==9 and role=='Neural':
                        w=solve(b,d,v,memo,line)
                        assert w['value']==expected and w['branch'][line[0]]==w['value']
                        focus.append(dict(context=j,d=d,answer=root['answer'],line=line,ranks=proof,**w))
    assert len(rows)==1200 and len(focus)==10
    put('results/proof-lines.z',zlib.compress(enc(rows),7))
    publish('endtrace.json',dict(summary=stats,pair9=focus,positions=len(memo)))
    print('Verified',len(rows),'principal lines and',sum(w['total'] for w in focus),'nodes in',len(focus),'complete pair-9 trees. No table given to players.')
if __name__=='__main__':main()
