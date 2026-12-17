"""Fixed analysis at the training-run level. Scores always from the first named player's perspective."""
from base19 import *
from statistics import NormalDist
mean=stats.mean
def tfit(x):
 n=len(x);c={24:2.06865761042,12:2.20098516}[n]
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
def power():
 rng=random.Random(190111)
 result=[]
 for s in [.024,.035,.05]:
    for regime in ['normal','asymmetric','shared']:
        levels=[1/(1+10**(-k/400))-.5 for k in [0,5,10,20]]
        wins=[0]*4;coverage=0;hw=0;N=30000
        for i in range(N):
            x=[rng.gauss(0,s) if regime!='asymmetric' else s*(.8*rng.gauss(0,1)+1.5*((rng.random()<.2)-.2)) for _ in range(24)]
            m=sum(x)/24;h=2.06865761042*math.sqrt(sum((u-m)**2 for u in x)/552)
            if regime=='shared':m+=rng.gauss(0,.005)
            coverage+=abs(m)<=h;hw+=h
            for j,d in enumerate(levels):wins[j]+=m+d>h
        result.append([s,regime,coverage/N,hw/N,[v/N for v in wins]])
 print(result);save19('power.json',result)
def gate():
 assert (R/'lock-evidence.json').exists()
 x=defaultdict(list)
 for w,z in read19('entrants.json').items():
    if z['contrast']!='primary':continue
    for lane in range(5):
        for f in (R/'games'/(w+'-'+str(lane))).glob('b*/manager.log'):
            games=re.findall(r'^Finished game (\d+) \((\w+) vs (\w+)\): (\S+) \{(.*?)\}',f.read_text(),re.M)
            assert len(games)==20
            for j,(i,u,v,r,h) in enumerate(games):
                assert j+1==int(i) and not re.search('crash|illegal|disconnect|stall',h,re.I)
                y={'1-0':1,'0-1':0,'1/2-1/2':.5}[r];x[z['fit']].append(y if u=='Janus' else 1-y)
 assert all(len(y)==400 for y in x.values())
 go=len(x)==24 and tfit([mean(y) for y in x.values()])[1]>.5
 print('conditional',go);save19('gate.json',dict(run=go))
if __name__=='__main__':power() if sys.argv[1]=='power' else gate()
