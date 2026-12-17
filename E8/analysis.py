"""E8 deterministic paired analysis, standard library. Positive savings are better."""
import statistics as st,csv,random,math,sys,json,collections,hashlib
from pathlib import Path
from collections import defaultdict,Counter
assert __debug__
out=Path('analysis')
tables=defaultdict(list)
def log(name,**row):tables[name].append(row)
def save():
    out.mkdir(exist_ok=True)
    for k,a in tables.items():
        with (out/(k+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(a[0]));w.writeheader();w.writerows(a)
def read(label):
    with open('raw/'+label+'.csv') as f:return list(csv.DictReader(f))
def pct(a,b):return 100*(1-b/a)
def ci(v):
    z=sorted(v);return z[int(.025*len(v))],z[int(.975*len(v))]
def tail(v):
    y=sorted(v,reverse=True);h=len(y)/20;i=int(h)
    return (sum(y[:i])+(h-i)*y[i])/h
def qt(v,q):return sorted(v)[math.ceil(len(v)*q)-1]
def wilson(k,n):
    p=k/n;z=1.959964;den=1+z*z/n
    a=p+z*z/(2*n);d=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return 100*(a-d)/den,100*(a+d)/den
def draws(groups):
    g=defaultdict(list)
    for i,v in enumerate(groups):g[v].append(i)
    rng=random.Random(8851)
    for _ in range(5000):yield [i for cell in g.values() for i in rng.choices(cell,k=len(cell))]
def boot(a,b,g):
    return ci([pct(sum(a[i] for i in z),sum(b[i] for i in z)) for z in draws(g)])
def loo(a,b):
    s=sum(a);t=sum(b)
    v=[pct(s-x,t-y) for x,y in zip(a,b)]
    return min(v),max(v)
def severe(x,y):return y>=x*2 and y-x>=5000
def stats(label,m,base,a,b,ids):
    n=len(a);rat=[y/x for x,y in zip(a,b)]
    delta=[y-x for x,y in zip(a,b)]
    lost=[max(0,x) for x in delta]
    order=sorted(range(n),key=lambda j:lost[j],reverse=True)
    total=sum(lost)
    k=sum(severe(x,y) for x,y in zip(a,b))
    if base==0 and m in (1,2,5,7,15,64) and n>=128:
        cum=0
        for rank,i in enumerate(order,1):
            cum+=lost[i]
            log('curves',arm=label,method=m,rank=rank,n=n,game=ids[i],loss=lost[i],cumulative=cum,total=total)
    def share(f):return sum(lost[j] for j in order[:math.ceil(n*f)])/max(1,total)
    w=wilson(k,n)
    log('loss',sample=label,base=base,method=m,roots=n,baseN=sum(a),visits=sum(b),saved=sum(a)-sum(b),pct=pct(sum(a),sum(b)),
        wins=sum(y<x for x,y in zip(a,b)),ties=rat.count(1),worse=sum(r>1 for r in rat),
        median=st.median(b),q90=qt(b,.9),q95=qt(b,.95),q99=qt(b,.99),maxN=max(b),topMean=tail(b),
        medianRatio=st.median(rat),maxRatio=max(rat),ratioGame=ids[rat.index(max(rat))],ratioExcess=delta[rat.index(max(rat))],
        **{'x'+str(t):sum(r>=t for r in rat) for t in [1.25,1.5,2,5,10]},
        severe=k,loRate=w[0],hiRate=w[1],cat=sum(y>=x*5 and y-x>=5000 for x,y in zip(a,b)),
        severity=sum(y-x for x,y in zip(a,b) if severe(x,y)),maxLoss=max(delta),worstGame=ids[order[0]],lossMass=total,
        gainMass=sum(a)-sum(b)+total,oracleGain=100*(min(sum(a),sum(b))-sum(b)+total)/min(sum(a),sum(b)),
        cvar=tail(lost),top1=share(.01),top5=share(.05),top10=share(.10),topSingle=max(lost)/max(1,total),
        looMin=loo(a,b)[0],looMax=loo(a,b)[1])
def analyze(label):
    raw=read(label)
    bank=defaultdict(dict)
    for r in raw:
        bank[int(r['method'])][r['game']]=r
        assert sum(int(q) for q in r['depths'].strip('.').split('.'))==int(r['n'])
        assert int(r['high'])+int(r['low'])+int(r['exact'])==int(r['n'])
        assert int(r['edges'])+int(r['d'])-(int(r['method'])<100)+int(r['again'])==int(r['n'])
    ids=list(bank[0]);g=[bank[0][i]['group'] for i in ids];n=len(ids)
    assert len(raw)==len(bank)*n
    def v(m,f='n'):return [int(bank[m][i][f]) for i in ids]
    def total(m,f):return sum(v(m,f))
    def loss(m):return [max(0,y-x) for x,y in zip(v(0),v(m))]
    for m in bank:
        assert v(m,'value')==v(0,'value')
        if label.endswith('ray'):
            for r in bank[m].values():
                a=original[label[:-3]][m][r['game']]
                assert all(a[k]==r[k] for k in r if k not in ('eval','ns'))
        def hist(name):return '.'.join(str(sum(map(int,z))) for z in zip(*(x[name].strip('.').split('.') for x in bank[m].values())))
        log('work',sample=label,method=m,roots=n,**{k:total(m,k) for k in 'n q ev gen scored edges see cuts first hits low high exact prefix scouts raises again redo probe demoted disputes eligible alarms wait agree conflict refute rankSum'.split()},
            firstPct=100*total(m,'first')/total(m,'cuts'),rankMean=total(m,'rankSum')/total(m,'cuts'),bins=hist('ranks'),depths=hist('depths'))
        if m:stats(label,m,0,v(0),v(m),ids)
        if m in (2,5,7,8,15,64):stats(label,m,1,v(1),v(m),ids)
    if 64 in bank:
        stats(label,64,15,v(15),v(64),ids)
        a,b=v(15),v(64)
        primary=label in ('test4','replica4','balanced4')
        low,high=boot(a,b,g) if n>=64 else ('','')
        log('contrast',sample=label,n=n,control=sum(a),challenge=sum(b),saving=pct(sum(a),sum(b)),lo=low,hi=high,
            worst=max(y-x for x,y in zip(a,b)),best=max(x-y for x,y in zip(a,b)),minLOO=loo(a,b)[0],maxLOO=loo(a,b)[1])
        if primary:
            ha,hb=loss(1),loss(64)
            risk=ci([tail([ha[i] for i in z])-tail([hb[i] for i in z]) for z in draws(g)])
            log('tailtest',sample=label,hard=tail(ha),rule=tail(hb),improvement=pct(tail(ha),tail(hb)),low=risk[0],high=risk[1],
                softRescue=sum(severe(x,y) and y-z>=5000 for x,y,z in zip(v(0),v(1),v(2))),
                capRescue=sum(severe(x,y) and y-z>=5000 for x,y,z in zip(v(0),v(1),v(5))),
                either=sum(severe(x,y) and y-min(z,t)>=5000 for x,y,z,t in zip(v(0),v(1),v(2),v(5))))
            for i,game in enumerate(ids):
                log('cases',arm=label,game=game,group=g[i],value=v(0,'value')[i],**{'m'+str(m):int(bank[m][game]['n']) for m in bank},
                    hardSevere=int(severe(v(0)[i],v(1)[i])),recovered=int(v(1)[i]-v(7)[i]),alarms=int(bank[7][game]['alarms']))
            for group in dict.fromkeys(g):
                for m in (0,1,2,5,7,15,64):
                    subset=[x for x in bank[m].values() if x['group']==group]
                    log('groups',arm=label,group=group,m=m,count=len(subset),visits=sum(int(x['n']) for x in subset))
    if label in ('test4','replica4'):
        original[label[:-1]]=bank
    if label in ('test5','replica5'):
        old=original[label[:-1]]
        for m in (1,2,5,7,15,64,100,101):
            u=[int(old[0][j]['n'])-int(old[m][j]['n']) for j in ids];w=[x-y for x,y in zip(v(0),v(m))]
            log('transfer',arm=label,method=m,n=n,win4=sum(i>0 for i in u),win5=sum(i>0 for i in w),both=sum(i>0 and j>0 for i,j in zip(u,w)),
                gain5if4=sum(j for i,j in zip(u,w) if i>0),gain5=sum(w),perfect=sum(max(0,j) for j in w))
def shifts():
    for p in sorted(Path('shifts').glob('*.csv')):
        arm=next(a for a in ('train','test','replica') if p.stem.endswith(a))
        ref={(x['game'],x['method']):x for x in read(arm+'4')}
        for m in ('1','2'):
            changed=[x for x in csv.DictReader(p.open()) if x['method']==m]
            old=[ref[x['game'],m] for x in changed]
            assert all(x['value']==y['value'] for x,y in zip(changed,old))
            a=[int(x['n']) for x in old];b=[int(x['n']) for x in changed]
            log('shift',condition=p.stem,m=m,n=len(a),old=sum(a),changed=sum(b),pct=pct(sum(a),sum(b)),benefit=sum(x>y for x,y in zip(a,b)),
                equal=sum(x==y for x,y in zip(a,b)),best=max(x-y for x,y in zip(a,b)),worst=max(y-x for x,y in zip(a,b)))
if __name__=='__main__':
    original={}
    for name in ['train4','train5','dev','balanced4']+[arm+d for arm in ('test','replica') for d in ('4','5','6','alt','ray','pvs')]:
        analyze(name)
    shifts()
    save()
    print(tables['tailtest'])
