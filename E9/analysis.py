from trials import *
from statistics import median,mean
from random import Random
from math import ceil
output=Path('analysis')
output.mkdir(exist_ok=True)
names=['test','replica']
def save(name,data):
 with (output/(name+'.csv')).open('w',newline='') as t:
    w=csv.DictWriter(t,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def pct(a,b):return 100*(1-b/a)
def ci(x,y):
 rng=Random(9017);n=len(x);z=[]
 for _ in range(5000):
    js=rng.choices(range(n),k=n)
    z.append(pct(sum(map(x.__getitem__,js)),sum(map(y.__getitem__,js))))
 z.sort()
 return z[124],z[4875]
def compare(a,b,boot=True):
 x,y=sum(a),sum(b);n=len(a)
 loo=[pct(x-u,y-v) for u,v in zip(a,b)]
 gains=[u-v for u,v in zip(a,b)]
 harm=sorted((max(0,-k) for k in gains),reverse=True)
 index=n//20
 lo,hi=ci(a,b) if boot else ('','')
 return dict(N=n,A=x,B=y,saved=x-y,pct=pct(x,y),lo=lo,hi=hi,medA=median(a),medB=median(b),
     meanA=x/n,meanB=y/n,p95A=sorted(a)[ceil(.95*n)-1],p95B=sorted(b)[ceil(.95*n)-1],
     wins=sum(k>0 for k in gains),worse=sum(k<0 for k in gains),worst=max(harm),best=max(gains),
     tail=(20*sum(harm[:index])+n%20*harm[index])/n,looMin=min(loo),looMax=max(loo))
def load(f):
 r=defaultdict(dict)
 for line in rows(f):
    m=int(line['method'])
    assert line['game'] not in r[m]
    r[m][line['game']]=line
 return r
def main():
 obj=select()
 assert json.dumps(obj,indent=2)==Path('nominees.json').read_text()
 A,B,W=[obj[k] for k in 'ABW']
 groups=['oldtest','oldreplica','pilot','deep','train4','train5','dev','stress4']+[a+t for a in names for t in ['4','5','6','alt','ray','q0','q2']]
 totals=[];pairs=[];individual=[];oracle=[]
 for group in groups:
    r=load((Path('survey') if group in groups[:7] else raw)/(group+'.csv'))
    ids=list(r[0])
    for m,t in r.items():
        assert list(t)==ids
        num=Counter()
        for g,line in t.items():
            assert line['value']==r[0][g]['value']
            c={k:int(v) for k,v in line.items() if k not in ['game','group','d','eval','qdepth','method','value','key','ns','pv']}
            assert c['n']==c['normal']+c['probe']+c['rework']==c['normal']+c['outerProbe']+c['outerRetry']
            assert c['scouts']==c['retry']+c['direct']+c['inside']+c['saved']+c['reject']+c['deferred']-c['returned']
            if group.endswith('ray'):
                standard=standard5[m][g]
                assert all(standard[k]==v for k,v in line.items() if k not in ('eval','ns'))
            num.update(c);num['hitgames']+=int(c['used']>0)
        totals.append(dict(sample=group,m=m,N=len(t),**num))
    if group in ['test5','replica5']:standard5=r
    tests=[(0,1),(1,8),(0,W),(A,B),(100,101),(1,7),(8,12),(8,19),(9,8),(102,103),(104,105),(106,107),(108,109)]
    for x,y in dict.fromkeys(tests+[(0,m) for m in r if m]):
        if x not in r or y not in r:continue
        a,b=[[int(r[m][g]['n']) for g in ids] for m in (x,y)]
        stats=compare(a,b,(x,y) in tests and group in ('test4','test5','replica4','replica5'))
        severe=sum(v>=2*u and v-u>=5000 for u,v in zip(a,b))
        pairs.append(dict(sample=group,x=x,y=y,**stats,severe=severe))
        if (x,y) in tests:
            for g,u,v in zip(ids,a,b):
                individual.append(dict(sample=group,x=x,y=y,game=g,base=u,other=v,gain=u-v,deltaRetry=int(r[x][g]['outerRetry'])-int(r[y][g]['outerRetry'])))
    for choices in [[0,1],[0,1,8],[A,B],[0,1,7,8,9,17,19,A,B]]:
        if set(choices)-set(r):continue
        vec=[[int(r[m][g]['n']) for g in ids] for m in choices]
        best=min(map(sum,vec));floor=sum(map(min,zip(*vec)))
        oracle.append(dict(sample=group,choices='.'.join(map(str,choices)),best=best,hindsight=floor,pct=pct(best,floor)))
 save('work',totals);save('cost',pairs);save('paired',individual);save('hindsight',oracle)
if __name__=='__main__':main()
