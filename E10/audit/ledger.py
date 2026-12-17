"""Independent E10 data quality, structural and uncertainty calculations."""
from pathlib import Path
from collections import Counter,defaultdict
from hashlib import sha256
from statistics import median,quantiles
from random import Random
import csv,json,sys
assert __debug__
base=Path(__file__).resolve().parents[1]
raw=base/'raw'
groups={};players={};openings={};aliases=set();armof={}
for arm in ['test','replica','stress','oldtest','oldreplica','oldstress']:
    p=(base.parent/'E9' if arm.startswith('old') else base)/'data'
    f=p/arm.removeprefix('old')
    ids=[]
    for line in f.with_suffix('.txt').read_text().splitlines():
        _,i,_,moves=line.split('|')
        assert i not in armof
        armof[i]=arm;ids.append(i)
        openings[i]=' '.join(moves.split()[:2])
    groups[arm]=ids
    players.update(json.loads(f.with_suffix('.json').read_text()).get('participants',{}))
for line in (base/'data/overlap.log').read_text().splitlines():
    if line.startswith('root IDs in earlier histories'):
        aliases.update(line.split()[5].split(',') if len(line.split())>5 else [])
assert len(aliases)==16 and len(players)==288
freq=Counter(p for t in players.values() for p in t)
returning={i for i,ps in players.items() if any(freq[p]>1 for p in ps)}
def pct(x,y):return 100*(x-y)/x
def interval(a,b,seed=73011):
    if '--point' in sys.argv:return []
    rng=Random(seed);s=[];n=len(a)
    for i in range(5000):
        idx=rng.choices(range(n),k=n)
        s.append(pct(sum(map(a.__getitem__,idx)),sum(map(b.__getitem__,idx))))
    if seed==10193:
        s.sort()
        return [s[125],s[4874]]
    q=quantiles(s,n=40,method='inclusive')
    return [round(x,4) for x in [q[0],q[-1]]]
def contrast(g,a,b):
    assert len(set(g))==len(g)==len(a)==len(b)
    A,B=sum(a),sum(b)
    def omit(block):
        t=[(x,y) for i,x,y in zip(g,a,b) if i not in block]
        return round(pct(*map(sum,zip(*t))),4)
    one=[pct(A-x,B-y) for x,y in zip(a,b)]
    def span(xs):return (round(min(xs),4),round(max(xs),4))
    print('game savings %, CI, wins/ties, omit one',round(pct(A,B),5),interval(a,b),sum(x>y for x,y in zip(a,b)),sum(x==y for x,y in zip(a,b)),span(one))
    by=defaultdict(set);who=defaultdict(set)
    for i in g:
        by[openings[i]].add(i)
        for p in players[i]:who[p].add(i)
    print('omit opening, player, all overlaps, all repeat players, jointly',span([omit(v) for v in by.values()]),span([omit(v) for v in who.values()]),omit(aliases),omit(returning),omit(returning|aliases))
def read(f):
    with f.open(encoding='utf-8-sig',newline='') as h:yield from csv.DictReader(h)
def pair(r):return int(r['m']),int(r['slots'])
def config(r):return (int(r['d']),int(r['ev']),int(r['arch']))
def digest(r):return tuple(int(r[k]) for k in ['n','value','key'])
def slotsize(m):
    if m==0:return 0
    if m in (99,1,2):return 184
    if m==4:return 40
    if m==5 or 14<=m<=21:return 24
    assert 0<m<=24
    return 16
def ledger():
    exact={};unique={};scores={};out={};n=0;nr=0
    for file in [base/'pilot.csv',base/'deep.csv',base/'devpilot.csv',*sorted((base/'dev').glob('*.csv')),*sorted(raw.glob('*.csv'))]:
        if 'scan' not in next(read(file),{}):continue
        by=defaultdict(set);pool=set();settings=set()
        for r in read(file):
            i=r['game'];m,w=pair(r);d,e,a=config(r)
            assert (m,w) not in by[i]
            settings.add((d,e,a))
            pool.add((m,w));by[i].add((m,w))
            assert scores.setdefault((i,d,e==1),int(r['value']))==int(r['value'])
            n+=1
            t={k:int(v) for k,v in r.items() if k not in ('pv','game')}
            assert t['q']==1
            assert t['scan']>=t['reads']>=t['match']>=t['used']>=max(t['cross'],t['older'],t['strong'])
            assert t['touched']<=min(t['scan'],w)
            assert t['used']+t['stores']+t['reject']==t['reads']
            assert t['unused']+t['once']+t['many']==t['stores']
            assert t['once']+2*t['many']<=t['used']
            assert t['merged']<=t['both']<=t['joins']
            assert 0<=t['stores']-t['evict']-t['joins']<=t['touched']
            assert (14<=m<=21 and w%4==0) or t['scan']==t['reads']
            assert t['key']==int(r['pv'].split('.')[0]) and t['n']>0
            if m in (2,3,7):assert t['older']==0
            if m in (3,8):assert t['cross']==0
            identity=(i,d,e==1,a,m,w)
            vals=tuple(r[k] for k in r if k not in ('ns','ev'))
            assert unique.setdefault(identity,vals)==vals
            rep=1 if m in (1,4,5,6,22,24,99) else 2 if m in (2,7) else m
            facts=(*digest(r),r['pv'])
            key=i,d,e==1,a,rep,w
            if key in exact:nr+=1
            assert exact.setdefault(key,facts)==facts,(file,i,m,w)
            out[i,d,e,a,m,w]=r
        assert len(settings)==1 and all(v==pool for v in by.values())
        arm=armof[next(iter(by))]
        assert groups[arm][:len(by)]==list(by)
        print('structural',file.name,arm,*next(iter(settings)),len(by),len(pool),len(pool)*len(by))
    print('records/equivalent comparisons/distinct',n,nr,len(out))
    return out
if __name__=='__main__':ledger()
