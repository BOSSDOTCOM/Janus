"""Read-only independent E8 statistical review, standard library only."""
from collections import Counter,defaultdict
from math import sqrt
from statistics import quantiles
from itertools import chain
from pathlib import Path
from hashlib import sha256
from random import Random
import csv,json,sys
assert __debug__
p=Path(__file__).resolve().parents[1]
def digest(path):return sha256(path.read_bytes()).hexdigest()
def csvrows(name):
    with (p/'raw'/f'{name}.csv').open(newline='') as f:
        yield from csv.DictReader(f)
fixed=[0,1,2,3,5,12,13,14,15,18,19,100,101,102,103]
contenders=[4,6,7,8,16,17,62,64,72]
def games(arm):return [tuple(row.split('|')) for row in (p/'data'/(arm+'.txt')).read_text().splitlines()]
def load(arm,tag,k,depth):
    ids=games(arm)[:k]
    gr={key:g for g,key,*_ in ids}
    v=defaultdict(dict)
    scores={}
    for r in csvrows(tag):
        g=r['game'];m=int(r['method'])
        assert g in gr and r['group']==gr[g] and g not in v[m]
        assert int(r['d'])==depth and not int(r['eval']) and not int(r['pvs'])
        assert scores.setdefault(g,int(r['value']))==int(r['value'])
        assert int(r['n'])==sum(int(r[s]) for s in ('low','high','exact'))
        assert int(r['n'])==int(r['edges'])+depth-int(m<100)
        assert int(r['pv'].split('.')[0])==int(r['key'])
        v[m][g]=int(r['n'])
    assert all(len(x)==k for x in v.values())
    return {m:[a[g] for g in gr] for m,a in v.items()}
def risk(values):
    desc=sorted(values,reverse=True)
    a,b=divmod(len(values),20)
    return (20*sum(desc[:a])+b*desc[a])/len(values)
def ratio(b,a):return 100*(a-b)/a
def rel(x,y):return ratio(sum(x),sum(y))
def loss(x,y):return [max(a-b,0) for a,b in zip(x,y)]
def severe(x,y,r=2):return {j for j,(a,b) in enumerate(zip(x,y)) if a>=b*r and a-b>=5000}
def wilson(k,n):
    z=1.959963984540054
    mid=(k+z*z/2)/(n+z*z)
    w=z*sqrt(k*(n-k)/n+z*z/4)/(n+z*z)
    return [round(100*(mid-w),3),round(100*(mid+w),3)]
def loohi(x):return tuple(round(a,4) for a in (min(x),max(x)))
def bootends(x):
    p=quantiles(x,n=40,method='inclusive')
    return tuple(round(a,4) for a in (p[0],p[-1]))
def verify():
    manifest=(p/'freeze.sha256').read_text().splitlines()
    for ln in manifest:
        h,f=ln.split(' ',1)
        assert digest(p/f)==h,f
    print('lock',len(manifest),digest(p/'freeze.sha256'))
    ids=set();states=set();paths=set()
    for arm in ('train','dev','test','replica','balanced'):
        meta=json.loads((p/'data'/(arm+'.json')).read_text())
        for group,g,fen,hist in games(arm):
            game,path=meta['games'][g]
            state=' '.join(fen.split()[:4])
            assert g==game[:16] and g not in ids and state not in states and path not in paths
            states.add(state);paths.add(path);ids.add(g)
    print('unique roots, identifiers and complete path digests',len(ids))
    # Recalculate nominations from the recorded training rows.
    objectives={}
    for depth,n in ((4,256),(5,64)):
        train=load('train',f'learn{depth}',n,depth)
        costs=Counter();first=Counter();cut=Counter()
        for row in csvrows('learn'+str(depth)):
            m=int(row['method'])
            costs[m]+=int(row['ns']);first[m]+=int(row['first']);cut[m]+=int(row['cuts'])
        for m in range(50,74):
            z=objectives.setdefault(m,dict(loss=0.,robust=0.))
            total=sum(train[m])
            # train cvar was signed, although the development contest uses positive-part excess
            tail=risk([x-y for x,y in zip(train[m],train[0])])
            z['loss']+=total/(2*sum(train[0]))
            z['robust']+=(total+.1*n*tail)/(2*sum(train[0]))
            if depth==4:z.update(visits4=total,first4=-first[m]/cut[m],clock4=costs[m],cvar4=tail)
    nominated={key:min(objectives,key=lambda m:objectives[m][key]) for key in objectives[50]}
    assert nominated==json.loads((p/'nominees.json').read_text())
    print('nominations',nominated)
    dev=load('dev','dev',256,4)
    times=Counter();freq=Counter()
    for layout in (0,1):
        for row in csvrows('devtime'+str(layout)):
            if int(row['round'])<0:continue
            m=int(row['method']);times[m]+=int(row['ns']);freq[m,row['game']]+=1
    assert all(freq[m,g]==4 for m in dev for _,g,*_ in games('dev'))
    ranks={}
    for r in csvrows('contest'):
        m=int(r['method'])
        tail=risk(loss(dev[m],dev[0]))
        obj=times[m]/times[0]+.1*256*tail/sum(dev[0])
        assert abs(obj-float(r['objective']))<1e-10 and int(r['visits'])==sum(dev[m]) and abs(times[m]/4e6-float(r['ms']))<1e-8
        ranks[m]=obj
    assert set(ranks)==set(fixed+contenders)==set(dev)
    print('fixed low development times',sorted((times[m]/4e6,m) for m in fixed)[:3])
    print('challenger objective',sorted((ranks[m],m) for m in contenders)[:3])
    print('pooled objective',sorted((ranks[m],m) for m in ranks)[:4])

def analyze(arm,do_boot=True):
    k=768 if arm!='balanced' else 256
    rec=games(arm)
    v=load(arm,arm+'4',k,4)
    assert set(v)==set(fixed+contenders+[9,10,11])
    print('\n',arm,digest(p/'raw'/(arm+'4.csv')))
    lead=min(fixed,key=lambda m:sum(v[m]))
    print('strongest fixed by visits',lead)
    for m in sorted(set([0,1,2,5,9,10,11,13,15,18,64,lead])):
        sev=severe(v[m],v[0]);cat=severe(v[m],v[0],5);x=loss(v[m],v[0])
        print('mode',m,sum(v[m]),'mass',sum(x),'tail',round(risk(x),4),'sev',len(sev),'cat',len(cat),'Wilson%',wilson(len(sev),k))
    sev=severe(v[1],v[0])
    helped=[{i for i in sev if v[1][i]-v[m][i]>=5000} for m in (2,5)]
    print('qualifying responses m2,m5,both,either',*(len(s) for s in [*helped,set.intersection(*helped),set.union(*helped)]))
    print('severe hard ID and age',[(rec[i][1],len(rec[i][3].split()),v[1][i]-v[0][i]) for i in sorted(sev)])
    print('candidate severe reduction',ratio(len(severe(v[64],v[0])),len(sev)) if sev else None)
    print('candidate severe vs hand',len(severe(v[64],v[15])),'hand severe vs candidate',len(severe(v[15],v[64])))
    clusters=defaultdict(list)
    for i,line in enumerate(rec):clusters[tuple(line[3].split()[:2])].append(i)
    print('opening clusters',len(clusters),'max',max(map(len,clusters.values())))
    pairs=list(dict.fromkeys([(64,15),(15,0),(64,18),(64,lead),(64,1)]))
    for m,b in pairs:
        x,y=v[m],v[b]
        sx,sy=sum(x),sum(y)
        leave=[ratio(sx-a,sy-c) for a,c in zip(x,y)]
        blocks=[ratio(sx-sum(x[i] for i in ix),sy-sum(y[i] for i in ix)) for ix in clusters.values()]
        print('visits',m,'vs',b,'saving%',round(rel(x,y),4),'wins/ties/loss',sum(a<c for a,c in zip(x,y)),sum(a==c for a,c in zip(x,y)),sum(a>c for a,c in zip(x,y)),'drop1',loohi(leave),'dropCluster',loohi(blocks))
    l={m:loss(v[m],v[0]) for m in (1,15,64)}
    for b in (1,15):
        tail=ratio(risk(l[64]),risk(l[b]))
        minus=lambda z,i:risk(z[:i]+z[i+1:])
        loo=[ratio(minus(l[64],i),minus(l[b],i)) for i in range(k)]
        blocks=[ratio(risk([x for j,x in enumerate(l[64]) if j not in s]),risk([x for j,x in enumerate(l[b]) if j not in s])) for s in map(set,clusters.values())]
        print('candidate tail reduction vs',b,round(tail,4),'drop1',loohi(loo),'dropCluster',loohi(blocks))
    if not do_boot:return
    rnd=Random(8851)
    reps=defaultdict(list)
    groups=defaultdict(list)
    for i,r in enumerate(rec):groups[r[0]].append(i)
    for repeat in range(5000):
        indexes=list(chain.from_iterable(rnd.choices(group,k=len(group)) for group in groups.values()))
        sums={m:sum(map(v[m].__getitem__,indexes)) for m in set(chain(*pairs))}
        tails={m:risk(list(map(l[m].__getitem__,indexes))) for m in (1,15,64)}
        for m,b in pairs:reps[m,b].append(ratio(sums[m],sums[b]))
        for b in (1,15):
            if tails[b]:reps['tail',b].append(ratio(tails[64],tails[b]))
    for key,item in reps.items():print('95% paired',key,bootends(item),'reps',len(item))
if __name__=='__main__':
    verify()
    for a in ('test','replica','balanced'):analyze(a,'--point' not in sys.argv)
    for a in ('test','replica'):
        if (p/'raw'/(a+'5.csv')).exists():
            arr=load(a,a+'5',144,5)
            print(a,'D5 vs hand %',rel(arr[64],arr[15]))
