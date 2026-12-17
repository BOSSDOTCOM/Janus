"""Fixed analysis at the training-run level. Scores always from the first named player's perspective."""
from lab18 import *
from statistics import NormalDist
mean=stats.mean
def tfit(x):
 n=len(x);c={16:2.13144954556,4:3.182446305}[n]
 mu=mean(x);se=stats.stdev(x)/n**.5
 return [mu,mu-c*se,mu+c*se]
def summary(x):
 m=mean(x);n=len(x);rng=random.Random(185731)
 y=sorted(sum(rng.choices(x,k=n))/n for _ in range(10000))
 return dict(scores=x,ci=tfit(x),sd=stats.stdev(x),median=stats.median(x),omit=[(sum(x)-z)/(n-1) for z in x],bootstrap=[y[249],y[-250]])
def elo(p):return 400*math.log10(p/(1-p)) if 0<p<1 else None
def risks(scores,within):
 mu=mean(scores);sd=stats.stdev(scores);tau=math.sqrt(max(0,sd**2-mean(within)))
 def adverse(m,s):return NormalDist().cdf((.5-m)/s) if s else float(m<.5)
 rng=random.Random(180588);b=[]
 for _ in range(10000):
    x,v=zip(*rng.choices(list(zip(scores,within)),k=len(scores)))
    w=stats.stdev(x);m=mean(x);t=math.sqrt(max(0,w*w-mean(v)))
    b.append((adverse(m,w),adverse(m,t),t))
 q=[sorted(v) for v in zip(*b)]
 ci=tfit(scores)
 return dict(tau=tau,sd=sd,noise=mean(within)**.5,prediction=[mu+(v-mu)*(1+len(scores))**.5 for v in ci[1:]],
             matchLoss=adverse(mu,sd),latentLoss=adverse(mu,tau),sensitivity=[[u[249],u[-250]] for u in q])
def compare(pairs):
 # fit -> opening index -> pair mean
 x=[mean(v.values()) for v in pairs.values()]
 y=[t for v in pairs.values() for t in v.values()]
 m=mean(y);d=1.96*stats.stdev(y)/len(y)**.5
 assert abs(mean(x)-m)<1e-10
 return summary(x)|dict(fits=list(pairs),elo=list(map(elo,tfit(x))),positive=sum(a>.5 for a in x),ties=x.count(.5),pairCI=[m-d,m+d],
     risk=risks(x,[stats.variance(v.values())/len(v) for v in pairs.values()]),hist=[y.count(k/4) for k in range(5)],perFit=[dict(bins=[list(z.values()).count(k/4) for k in range(5)],se=stats.stdev(z.values())/len(z)**.5) for z in pairs.values()])
def bridge(first,second):
 return summary([mean(v[i]-second[g][i] for i in v) for g,v in first.items()])
def sim(var):
 rng=random.Random(1819);N=12000;d=1/(1+10**(-.05))-.5;out=[]
 for sd in [0,.01,.02,.04,.07]:
    for law in ['normal','skew']:
        hit=up=equiv=0
        for j in range(N):
            x=[rng.gauss(0,(var/200)**.5)+sd*(rng.gauss(0,1) if law=='normal' else (1 if rng.random()<.2 else -.25)*2) for _ in range(16)]
            m=sum(x)/16;h=2.13144954556*(sum((v-m)**2 for v in x)/240)**.5
            hit+=abs(m)<=h;up+=m+d>h;equiv+=abs(m)+h<d
        out.append([var,sd,law,((var/200+sd**2)/16)**.5,hit/N,up/N,equiv/N])
 return out
if __name__=='__main__':
 print('variance tau law SE coverage power20 contained20')
 for v in sorted(set([.104,float(sys.argv[1])])):
    for z in sim(v):print(*z)
