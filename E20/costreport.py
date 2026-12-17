"""Attribution on the same trace, and uninstrumented live prices with full changing trees."""
from evidence20 import *
import livecost as lc
import pathcost as pc
import free20 as free
def rawms(a,p):
 arms=lc.ARMSP if p else lc.ARMS0
 for r in lc.blocks.read(lc.gname(a,p)):
    i=r['i'];u={}
    for j,k,m,q in r['events']:
        x=u.setdefault(m,{}).setdefault(k,{})
        x[j]=q['wall']
    yield dict(i=i,a=a,ms=u,diag=r['timed'])
def live(z):
 totals={};watched={}
 for m in ('4','N','5','positive'):
    cases=[(q,q['ms'][m]) for q in z if m in q['ms']]
    if not cases:continue
    r=totals[m]=dict(n=len(cases),ms={},comparison={})
    for k in cases[0][1]:
        v=[mean(c[k].values()) for q,c in cases]
        r['ms'][k]=dist(v)
    def compare(a,b,budget=None):
        def entry(q,c,j):
            base=c if budget is None else q['ms'][budget]
            if j is None:return (q['a'],q['i']),0,mean(c[a].values()),mean(base[b].values())
            return (q['a'],q['i']),0,c[a][j],base[b][j]
        samples=[entry(q,c,None) for q,c in cases]
        changes=sorted((1-i/j,k) for k,f,i,j in samples)
        def phase(j):return ratio([entry(q,c,j) for q,c in cases])
        out=dict(pooled=ratio(samples),first=phase(0),mirrored=phase(1),median=stats.median(x for x,k in changes),best=changes[-1],worst=changes[0])
        r['comparison'][a+'/'+b]=out
    if m=='positive':compare('Repeat','Repeat','N')
    else:
        for baseline in [k for k in cases[0][1] if k!='Neural']:compare('Neural',baseline)
        if 'H' in cases[0][1]:compare('Hbuild','H')
 for k in z[0]['diag']:
    vals=[q['diag'][k] for q in z];n=sum(v['total'] for v in vals)
    counts={field:mean(v[field] for v in vals) for field in ('us','wall','depth','evals','total','completed','qnodes','probes','hits','worker','table','fallback')}
    counts.update(abandoned=1-sum(v['completed'] for v in vals)/n,depths=dist(v['depth'] for v in vals),tails=dist(v['wall'] for v in vals),stopped=sum(v['total']>v['completed'] for v in vals))
    watched[k]=counts
 return dict(whole=totals,interrupted=watched)
def price(rows,work):
 m=defaultdict(lambda:defaultdict(list));y=defaultdict(list)
 for a,n,q in work:
    for event,delta in q['kernels']:y[event].append(delta/q['kernelCalls'])
    for f,j,ns,checksum in q['raw']:m[f][j].append(ns/q['passes'])
 h={}
 for f,z in m.items():
    r=h[str(f)]={}
    for j,v in z.items():
        r[str(j)]=mean(v)
    def vs(j,k):
        return ratio([((a,i),'null',mean(z[j][t*2:t*2+2]),mean(z[k][t*2:t*2+2])) for t,(a,i,q) in enumerate(work)])
    r['eagerGain']=vs(2,3);r['lazyGain']=vs(4,3)
    r['calls']=sum(v[1] for a,i,q in work for v in q['thinned'] if v[0]==f)
    r['delayed']=sum(v[2] for a,i,q in work for v in q['thinned'] if v[0]==f)
    r['perEdit']=r['calls']/sum(q['changes'] for a,i,q in work)
    assert len(z[0])==2*len(work)
 # Paired per-root kernels show tails, not independent samples of training or games.
 kernels={k:dist(mean(v[t:t+2]) for t in range(0,len(v),2)) for k,v in y.items()}
 raw={k:sum(q[k] for a,i,q in work) for k in ('n','evals','changes','direct','returns','ascents')}
 x=h['8'];cnt=len(work)
 raw.update(bareNs=x['0']*cnt,editNs=(x['1']-x['0'])*cnt,headNs=(x['2']-x['1'])*cnt,refreshNs=(x['5']-x['0'])*cnt,
         editsPerVisit=raw['changes']/raw['n'],queriesPerVisit=raw['evals']/raw['n'],unread=1-raw['direct']/raw['changes'])
 raw['editFraction']=raw['editNs']/(raw['headNs']+raw['editNs'])
 raw['breakEven']=(raw['editNs']/raw['changes'])/(raw['refreshNs']/raw['evals'])
 raw['shareOfTrace']=(raw['editNs']+raw['headNs'])/(x['2']*cnt)
 def winners(k):
    return sorted(f for f,r in h.items() if r[k]['mean']>0)
 return dict(n=len(work),events=raw,kernels=kernels,thin=h,eager=winners('eagerGain'),lazy=winners('lazyGain'))
def decomposition(a,z,work):
 # Purely algebraic at the whole-search level, visits are a denominator rather than an experimentally fixed burden.
 answers={q['i']:q for q in lc.blocks.read(free.group(a))}
 parts={}
 for k in [k for k in free.OBS if k in z[0]['ms']['4'] or k=='H']:
    timed=k if k in z[0]['ms']['4'] else 'Hbuild'
    total=sum(mean(q['ms']['4'][timed].values()) for q in z)
    calls=sum(answers[q['i']]['arms'][k]['4']['evals'] for q in z)
    visits=sum(answers[q['i']]['arms'][k]['4']['total'] for q in z)
    parts[k]=dict(n=len(z),visits=visits,ms=total,evals=calls,nsPerVisit=total*1e6/visits)
 nn=parts['Neural']
 for k,base in parts.items():
    # Symmetric two-factor partition, milliseconds for the whole test.
    price=(nn['nsPerVisit']-base['nsPerVisit'])*(nn['visits']+base['visits'])/2e6
    volume=(nn['visits']-base['visits'])*(nn['nsPerVisit']+base['nsPerVisit'])/2e6
    assert abs(volume+price-(nn['ms']-base['ms']))<1e-7
    base.update(priceComponent=price,treeComponent=volume)
 return parts
def evaluate(dev=False):
 pin(0);guard(dev)
 out={}
 for port in [False,True]:
    target=out['native' if not port else 'x64']={}
    jobs=['choice'] if dev else lc.ORD
    allobs=[];merged=[]
    for a in jobs:
        rec=obj(pc.blocks.target(pc.group(a,port),'0000')/'startup.json')
        z=list(rawms(a,port));path=[(a,v['i'],v) for v in pc.blocks.read(pc.group(a,port))]
        assert sorted(q['i'] for q in z)==sorted(i for b,i,v in path)
        y=target[a]=dict(starts=rec,prices=price(z,path),whole=live(z),decomposition=decomposition(a,z,path))
        allobs.extend(z);merged.extend(path)
        print(a,port,len(z),'D4',round(y['whole']['whole']['4']['comparison']['Neural/FreshSum']['pooled']['mean'],4))
    target['pooled']=dict(prices=price(allobs,merged),whole=live(allobs))
 publish('cpu.json',out,dev)
if __name__=='__main__':evaluate('trial' in sys.argv)
