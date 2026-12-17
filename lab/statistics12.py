"""Fixed pair scores, conservative bounded interval, and optional predeclared simple SPRT."""
from math import log,log10,sqrt,ceil
import random,statistics
def rating(s):return 400*log10(s/(1-s)) if 0<s<1 else None
def interval(x):
 r=random.Random(12002)
 groups=list(x)
 draws=sorted(sum(r.choices(groups,k=len(groups)))/len(groups) for _ in range(10000))
 return [draws[250],draws[9749]]
def summary(pairs,families):
 n=len(pairs)
 scores=[(a+b)/2 for a,b in pairs]
 games=sum(pairs,[])
 hist=[scores.count(i/4) for i in range(5)]
 mu=sum(scores)/n
 delta=sqrt(log(40)/(2*n))
 lo,hi=max(0,mu-delta),min(1,mu+delta)
 fam=set(families)
 omit=[statistics.mean(x for x,g in zip(scores,families) if g!=k) for k in fam] if len(fam)>1 else [mu]
 rho=statistics.variance(scores) if n>1 else None
 return dict(n=n,wdl=[games.count(x) for x in [1,.5,0]],penta=hist,score=mu,elo=rating(mu),
             bootstrap=interval(scores),bounded=[lo,hi],boundedElo=[rating(lo),rating(hi)],
             leaveFamily=[min(omit),max(omit)],families=len(fam),variance=rho,
             pairsFor10=power(rho,10) if rho else None)
def power(variance,elo):
 return ceil((1.959964+.841621)**2*variance/(1/(1+10**(-elo/400))-.5)**2)
def sequential(bins,p0,p1,cap,alpha=.05,beta=.05):
 # Likelihood-ratio martingale boundaries, conservative for two simple laws.
 assert len(p0)==len(p1)==5 and cap>0 and 0<alpha<1 and 0<beta<1
 for p in (p0,p1):assert min(p)>0 and abs(sum(p)-1)<1e-10
 s=0
 for n,k in enumerate(bins[:cap],1):
    assert k in range(5)
    s+=log(p1[k]/p0[k])
    if s>=-log(alpha):return 'H1',n
    if s<=log(beta):return 'H0',n
 return 'open',min(cap,len(bins))
if __name__=='__main__':
 import sys,json
 print(sequential(**json.load(open(sys.argv[1]))))
