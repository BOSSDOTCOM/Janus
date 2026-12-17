"""Reusable diagnostics. All intervals in this module are descriptive, never the competitive decision."""
from util20 import *
from stats20 import quantile
from functools import lru_cache
import zlib
critical=lru_cache(None)(quantile)
mean=stats.fmean
def dist(arr):
 v=sorted(arr);n=len(v)
 if not n:return dict(n=0)
 return dict(n=n,mean=mean(v),median=stats.median(v),p10=v[(n-1)//10],p90=v[int(.9*(n-1))],low=v[0],high=v[-1])
def uncertainty(rows):
 # triples (root,fit,value). First collapse within cell, then form ordinary crossed margins.
 # Smaller samples have incomplete cells only when a whole stratum is absent.
 x=defaultdict(list)
 for a,b,y in rows:x[a,b].append(y)
 if not x:return dict(n=0)
 u=defaultdict(list);v=defaultdict(list)
 for (a,b),z in x.items():
    y=mean(z);u[a].append(y);v[b].append(y)
 assert len(u)*len(v)==len(x)
 ca=list(map(mean,u.values()));cb=list(map(mean,v.values()))
 assert abs(mean(ca)-mean(cb))<1.e-7*max(1.,abs(mean(ca)))
 def detail(t):
    if len(t)<2:return (None,None)
    df=len(t)-1
    se=stats.stdev(t)/math.sqrt(len(t))
    return (se,critical(.975,df)*se)
 ra,ha=detail(ca);rb,hb=detail(cb)
 half=None
 if ra is not None:
    half=ha if rb is None else critical(.975,min(len(ca),len(cb))-1)*math.hypot(ra,rb)
 return dict(n=len(u),fits=len(v),mean=mean(ca),rootSE=ra,fitSE=rb,rootHalf=ha,fitHalf=hb,half=half,interval=None if half is None else [mean(ca)-half,mean(ca)+half],fitRange=[min(cb),max(cb)])
def ratio(rows):
 # root, fit, new, old. Positive means reduction. Standard error by centered paired influence.
 if not rows:return dict(n=0)
 a=math.fsum(r[2] for r in rows);b=math.fsum(r[3] for r in rows)
 assert b>0
 y=1-a/b
 q=uncertainty((r,s,y+(d*a/b-c)*len(rows)/b) for r,s,c,d in rows)
 assert abs(q['mean']-y)<1e-9
 return dict(q,new=a,base=b,counts=[sum(c<d for r,s,c,d in rows),sum(c==d for r,s,c,d in rows),sum(c>d for r,s,c,d in rows)])
def groups(rows,key):
 out=defaultdict(list)
 for q in rows:out[key(q)].append(q)
 return dict(out)
def guard(dev):
 if not dev:assert (R/'lock-evidence.json').exists(),'No inference before closing the archive'
def publish(file,data,dev=False):
 guard(dev)
 dest=R/('verification/results' if dev else 'results')/file
 raw=enc(data)
 put(dest,zlib.compress(raw,7) if file.endswith('.z') else raw)
 return data
def unpack_result(file,dev=False):
 f=R/('verification/results' if dev else 'results')/file
 return json.loads(zlib.decompress(f.read_bytes())) if file.endswith('.z') else obj(f)
def subsets(dev):
 return {'choice':['choice']} if dev else {'test':['test'],'rep':['rep'],'both':['test','rep'],'panel':['panel'],'exposed':['exposed']}
def sets(dev,roots):
 return {k:[q for q in roots if q['a'] in values] for k,values in subsets(dev).items()}
def fixture():
 m=uncertainty([(i,j,i+2*j) for i in range(12) for j in range(4)])
 r=ratio([(i,j,i+2*j,i+2*j+1) for i in range(12) for j in range(4)])
 z=uncertainty([(i,0,i) for i in range(5)])
 assert m['mean']==8.5 and abs(m['fitSE']-math.sqrt(5/3))<1e-10
 assert abs(r['mean']-1/9.5)<1.e-10 and r['counts']==[48,0,0] and z['fitHalf'] is None
 print('PASS crossed intervals')
if __name__=='__main__':fixture()