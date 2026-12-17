"""Independent threshold checks using E9's python-chess oracle, no table or inherited move ordering."""
from account import *
import sys,time
sys.path.insert(0,str(Path('../../E9/checks').resolve()))
import deep
chess=deep.chess
deep.deadline=time.process_time()+180
deep.visits=0
def move(k):
    m=chess.Move(k//512,k//8%64,(k%8)+1 if k%8 else None)
    assert deep.key(m)==k
    return m
def parts(row,k):return tuple(map(int,row[k].strip('.').split('.')))
def check(arm,d):
    roots={r.split('|')[1]:r.split('|')[-1] for r in Path('../../E9/data',arm+'.txt').read_text().splitlines()}
    replays=lines=sites=direct=0
    before=deep.visits
    for game,g in groups(arm,d).items():
        b=chess.Board()
        for u in roots[game].split():b.push_uci(u)
        score=int(g[0,0]['score'])
        fen=b.fen()
        pvs=set()
        for r in g.values():
            assert int(r['score'])==score
            pv=parts(r,'pv')
            replays+=1
            if pv not in pvs:
                deep.checkpv(b,pv,d,score)
                assert b.fen()==fen
                pvs.add(pv);lines+=1
        if (0,-1) not in g:continue
        z=g[0,-1]
        sites+=1
        p,a,beta,lo,hi,ret=[int(z[k]) for k in ('p','a','b','lo','hi','bound')]
        path=parts(z,'path')
        assert len(path)==p
        for k in path:
            assert b.is_legal(move(k)) and not deep.draw(b)
            b.push(move(k))
        assert lo<=hi and (hi<=a or lo>=beta)
        if ret>=beta:lo=max(lo,ret)
        elif ret<=a:hi=min(hi,ret)
        else:raise AssertionError('failed to cut again')
        if int(z['exact']):lo=max(lo,ret);hi=min(hi,ret)
        assert lo<=hi
        if lo>-32000:
            assert deep.neg(b,d,p,lo-1,lo)>=lo,(game,lo)
            direct+=1
        if hi<32000:
            assert deep.neg(b,d,p,hi,hi+1)<=hi,(game,hi)
            direct+=1
    print(arm,d,'runs',replays,'lines',lines,'sites',sites,'thresholds',direct,'visits',deep.visits-before,flush=True)
for d in (4,5,6):
    for arm in ['test','replica']:check(arm,d)
print('PASS independently replayed legal lines and proved site bounds',deep.visits)
