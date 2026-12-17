"""Protected pair-then-fit inference. Stdlib only. Fixed sample."""
from util20 import *
from statistics import mean,stdev,NormalDist
def tcdf(x,df):
 # Integral of cos^(df-1) between zero and atan(t/sqrt(df)).
 def I(t):
    s,c=math.sin(t),math.cos(t)
    k=df-1
    a=s if k%2 else t
    for j in range(2+k%2,k+1,2):a=(s*c**(j-1)+(j-1)*a)/j
    return a
 return .5+.5*I(math.atan(x/math.sqrt(df)))/I(math.pi/2)
def quantile(p,df):
 lo=0;hi=160
 for _ in range(68):
    m=(lo+hi)*.5
    if tcdf(m,df)>p:hi=m
    else:lo=m
 return (lo+hi)/2
def elo(p):
 if not (0<p<1):return None
 return 400*math.log10(p/(1-p))
def advantage(elo):return 1/(1+10**(-elo/400))-.5
def limits(means,level=.975):
 mu=stats.fmean(means)
 sd=stats.stdev(means,mu);k=len(means)
 half=quantile(.5+level*.5,k-1)*sd/math.sqrt(k)
 lo=mu-half;hi=mu+half
 return dict(level=level,n=k,mean=mu,sd=sd,lower=lo,upper=hi,elo=elo(mu),bounds=[elo(lo),elo(hi)])
def paired(groups,n,k):
 assert len(groups)==n
 keys=set();points={};pairs=Counter();wdl=Counter()
 for fit,starts in groups.items():
    assert len(starts)==k
    ps=[]
    for game,z in starts.items():
        assert game not in keys and len(z)==2 and set(z)=={'w','b'}
        keys.add(game)
        assert all(y in [0,.5,1] for y in z.values())
        ps.append(sum(z.values())/2)
        wdl.update(z.values());pairs[round(4*ps[-1])]+=1
    points[fit]=stats.fmean(ps)
 a=list(points.values())
 protected=limits(a)
 leave={f:stats.fmean(v for j,v in points.items() if j!=f) for f in points}
 return dict(means=points,protected=protected,ordinary=limits(a,.95),wdl=[wdl[y] for y in [1,.5,0]],bins=[pairs[i] for i in range(5)],dropFit=leave)
def test():
 for n,threshold in [(1,12.706205),(2,4.302653),(9,2.262157),(15,2.131450),(23,2.068658)]:
    assert abs(quantile(.975,n)-threshold)<1.e-6
 assert abs(quantile(.9875,1)-1/math.tan(.0125*math.pi))<1.e-10
 for x in [-200,-10,1,20,35,90]:assert abs(elo(.5+advantage(x))-x)<1e-10
 z={i:{i*2+j:dict(w=j,b=.5) for j in range(2)} for i in range(16)}
 v=paired(z,16,2)
 assert v['protected']['mean']==.5 and v['bins']==[0,16,0,16,0] and v['wdl']==[16,32,16]
 bad=[]
 for kind in ['pseudoreplication','colors','repeatedStart','missing']:
    def check():
        q=json.loads(json.dumps(z))
        if kind=='colors':q['0']['0']={'w':1}
        if kind=='repeatedStart':q['1']['0']=q['1'].pop('2')
        if kind=='missing':q.pop('0')
        paired(q,64 if kind=='pseudoreplication' else 16,2)
    try:check()
    except AssertionError:bad.append(kind)
 assert len(bad)==4
 put('checks/statistics.json',dict(rejected=bad,example=v,protected={n:quantile(.9875,n-1) for n in [16,20,24]}))
def power():
 q=obj('qualification/winners.json')
 sd=max(.26,*q['pairSD'].values())
 result=[]
 for n in [16,20,24]:
    for k in [150,200,250]:
        crit=quantile(.9875,n-1)
        for process in [.0,.012,.025]:
            mix=math.hypot(sd/math.sqrt(k),process)
            se=mix/math.sqrt(n);tests=[0,5,10,20]
            criterion=crit+NormalDist().inv_cdf(.8)
            rng=random.Random(200531+n+int(process*1000)+k)
            wins={a:0 for a in tests};tries=12000
            neither=0;both=Counter()
            mu=advantage(10)
            for i in range(tries):
                # Shared random process and reversed-start shocks couple contrasts under a joint null.
                aa=0.;bb=0.;aa2=0.;bb2=0.
                for j in range(n):
                    x=rng.gauss(0,mix)
                    y=.5*x+math.sqrt(.75)*rng.gauss(0,mix)
                    aa+=x;bb+=y;aa2+=x*x;bb2+=y*y
                a=aa/n;b=bb/n
                t=crit*math.sqrt((aa2-aa*a)/(n*(n-1)))
                u=crit*math.sqrt((bb2-bb*b)/(n*(n-1)))
                neither+=abs(a)<=t and abs(b)<=u
                for e in tests:
                    d=advantage(e)
                    wins[e]+=a+d>t
                    both[e]+=a+d>t and b+d>u
            result.append(dict(fits=n,starts=k,pairSD=sd,latent=process,half=crit*se,scale80=elo(.5+criterion*se),
                coverage=neither/tries,trials=tries,detect={e:v/tries for e,v in wins.items()},both={e:both[e]/tries for e in tests}))
 put('power.json',result)
 for r in result:
    if r['starts']==200 and r['latent']==.012:print(r)
if __name__=='__main__':test();power() if 'power' in sys.argv else None
