"""Independent legality, exact reply and bound checks using the archived python-chess source."""
from pathlib import Path
from collections import defaultdict
import sys,csv,time
assert __debug__
home=Path(__file__).resolve().parent
root=home.parents[1]
sys.path.insert(0,str(root/'E8'/'external'))
from verify import chess,fast_eval,drawn,key,evaluate
dest=home/sys.argv[1]
start=time.process_time()
def load(name):
    for row in csv.DictReader((dest/(name+'.csv')).open()):
        yield row['game'],int(row['d']),int(row['pvs']),{k:int(v) if k not in ('game','policy') else v for k,v in row.items()}
def challenge(b,ply,limit,a,z):
    global count
    count+=1
    if count%4096==0 and time.process_time()-start>85:raise TimeoutError('Independent CPU budget')
    if not any(b.generate_legal_moves()):return ply-30000 if b.is_check() else 0
    if drawn(b):return 0
    if ply==limit+1:return fast_eval(b)
    if ply==limit and not b.is_check():
        a=max(a,fast_eval(b))
        if a>=z:return z
        moves=list(b.generate_legal_captures())
        if b.pawns&b.occupied_co[b.turn]&(chess.BB_RANK_2|chess.BB_RANK_7):
            moves+= [m for m in b.generate_legal_moves() if m.promotion and not b.is_capture(m)]
    else:moves=list(b.generate_legal_moves())
    moves.sort(key=lambda m:(m.promotion or 0,b.piece_type_at(m.to_square) or 0),reverse=True)
    for m in moves:
        b.push(m); a=max(a,-challenge(b,ply+1,limit,-z,-a)); b.pop()
        if a>=z:return z
    return a
def main():
    global count
    paths={line.split('|')[1]:line.split('|')[3] for line in (root/'E8/data/train.txt').read_text().splitlines()}
    candidates=defaultdict(dict)
    for g,d,p,c in load('candidates'):
        k=c['key']
        assert k not in candidates[g,d,p]
        candidates[g,d,p][k]=c
    first=defaultdict(int)
    totals=defaultdict(int)
    count=0
    for g,d,p,r in load('sites'):
        if r['policy']!='base':continue
        b=chess.Board()
        for u in paths[g].split():b.push_uci(u)
        moves={key(m):m for m in b.legal_moves}
        assert r['move'] in moves
        if not r['legal']:continue
        b.push(moves[r['child']])
        moveSet={key(m):m for m in b.legal_moves}
        assert len(moveSet)==r['legal'] and moveSet.keys()==candidates[g,d,p].keys() and not drawn(b)
        idx=(d,p,int(r['cut']>=0))
        # First PVS proof and non-proof in D4 and D5. D6 probes restricted to
        # a single candidate to keep this check bounded.
        sample=p and first[idx]==0
        first[idx]+=1
        for k,c in candidates[g,d,p].items():
            m=moveSet[k]
            assert c['piece']==b.piece_type_at(m.from_square)-1
            assert c['promo']==(m.promotion-1 if m.promotion else 0)
            b.push(m)
            assert b.is_check()==bool(c['check']) and b.legal_moves.count()==c['degree']
            assert fast_eval(b)==evaluate(b,0)
            if sample and (d<=5 or c['rank']==1):
                v=c['exact']
                assert -challenge(b,2,d,-v-1,-v+1)==v,(g,d,p,m,v)
                totals[d]+=1
            b.pop()
        if sample:print('Checked',g,d,p,r['cut']>=0,'total labels',totals[d],'visits',count,flush=True)
    print('PASS',sum(first.values()),'reply sets',sum(map(len,candidates.values())),'legal candidates',dict(totals),'certified exact values',count,'visits')
if __name__=='__main__':main()
