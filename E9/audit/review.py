"""Independent E9 gate recalculation. No imports from the author's analysis."""
from collections import defaultdict,Counter
from statistics import median,quantiles
from random import Random
from pathlib import Path
from hashlib import sha256
from itertools import groupby
import csv,sys
assert __debug__
base=Path(__file__).resolve().parents[1]
raw=base/'raw'
def read(p):
    with p.open(newline='',encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)
def inventories():
    groups={}; openings={}; named={}; aliases=set()
    for a in ('test','replica','stress','dev','train','oldtest','oldreplica'):
        fn=(base if a in ('test','replica','stress') else base.parent/'E8')/'data'/(a.removeprefix('old')+'.txt')
        seq=[]
        for row in fn.read_text().splitlines():
            k,g,_,prefix=row.split('|')
            assert g not in groups
            seq.append(g)
            groups[g]=k;openings[g]=' '.join(prefix.split()[:2])
        named[a]=seq
    for row in (base/'data/overlap.log').read_text().splitlines():
        if row.startswith('root IDs in earlier histories '):aliases.update(filter(None,row.removeprefix('root IDs in earlier histories ').strip().split(',')))
    assert len(aliases)==26
    return groups,openings,named,aliases
groups,openings,named,aliases=inventories()
def digest(r):return tuple(int(r[k]) for k in ('n','value','key'))
def same(r):return tuple(r[k] for k in r if k not in {'ns','eval'})
def structurals():
    checks={};scores={};game_rows={};controls=0
    for file in sorted((base/'survey').glob('*.csv'))+sorted(raw.glob('*.csv')):
        if 'outerProbe' not in next(read(file),{}):continue
        n=0;uids=[];pool=set();by=defaultdict(dict);types=set()
        legacy=file.stem in ('oldtest','oldreplica')
        if legacy:
            records={(r['game'],int(r['method']),int(r['pvs'])):r for tag in ('4','pvs') for r in read(base.parent/f'E8/raw/{file.stem[3:]}{tag}.csv')}
        for r in read(file):
            n+=1
            g=r['game'];m=int(r['method']);d=int(r['d']);ev=int(r['eval']);q=int(r['qdepth'])
            assert g in groups and groups[g]==r['group']
            if g not in by:uids.append(g)
            assert m not in by[g]
            by[g][m]=r;pool.add(m);types.add((d,ev,q))
            x={k:int(v) for k,v in r.items() if k not in ('game','group','pv')}
            v=x['n']
            assert v==sum(x[k] for k in ('normal','probe','rework'))
            assert v==sum(x[k] for k in ('narrow','middle','wide'))
            assert v==x['edges']+x['retry']+max(1,d-1)
            assert x['scouts']==sum(x[k] for k in ('reject','direct','inside','saved','retry'))+x['deferred']-x['returned']
            assert 0<=x['returned']<=min(x['retry'],x['deferred'])
            assert x['outerProbe']+x['outerRetry']==x['probe']+x['rework']
            assert x['scouts']<=x['probe'] and x['retry']<=x['rework']
            assert x['known']>=x['saved'] and x['known']<=x['scouts'] and x['stronger']<=x['scouts']
            assert x['used']<=x['compatible']<=x['reads'] and x['joined']<=x['stores']
            assert x['reads']==x['stores']+x['used']
            assert x['key']==(int(r['pv'].split('.')[0]) if r['pv'] else -1)
            if legacy and m in (0,1,100,101):
                old=records[g,15 if m<100 else 0,m%2]
                assert all(old[k]==r[k] for k in ('n','value','key','q','ev','cuts','pv','first','hits','scouts','edges','gen'))
                controls+=1
            label=g,d,(0 if ev==2 else ev),q
            assert scores.setdefault(label,x['value'])==x['value']
            assert checks.setdefault((*label,m),same(r))==same(r),(file,g,m)
            game_rows[g,d,ev,q,m]=digest(r)
        assert len(types)==1 and n==len(pool)*len(by)
        a,=[a for a,lst in named.items() if lst[:len(by)]==uids]
        print(file.name,a,*next(iter(types)),len(by),len(pool),n)
    assert controls==1536
    print('legacy matches',controls,'distinct search settings',len(game_rows))
    return game_rows
def pct(x,y):return 100*(x-y)/x
def interval(x,y,seed=9017):
    if '--point' in sys.argv:return []
    rng=Random(seed)
    n=len(x)
    samples=[]
    for i in range(5000):
        draw=rng.choices(range(n),k=n)
        samples.append(pct(sum(map(x.__getitem__,draw)),sum(map(y.__getitem__,draw))))
    q=quantiles(samples,n=40,method='inclusive')
    return [round(u,4) for u in (q[0],q[-1])]
def contrast(G,x,y,pop=True):
    assert len(G)==len(x)==len(y) and len(set(G))==len(G)
    sx=sum(x);sy=sum(y)
    def omit(cond):
        row=[(a,b) for g,a,b in zip(G,x,y) if not cond(g)]
        return pct(*map(sum,zip(*row)))
    one=[pct(sx-a,sy-b) for a,b in zip(x,y)]
    cluster=[omit(lambda g:openings[g]==o) for o in {openings[g] for g in G}]
    print('sums',sx,sy,'saving %',round(pct(sx,sy),5),'paired',interval(x,y) if pop else [],'wins/ties',sum(a>b for a,b in zip(x,y)),sum(a==b for a,b in zip(x,y)))
    print('LOO',round(min(one),4),round(max(one),4),'opening',round(min(cluster),4),round(max(cluster),4),'excluding overlap',round(omit(lambda g:g in aliases),4))
if __name__=='__main__':
    ledger=structurals()
