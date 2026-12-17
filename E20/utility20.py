"""Post-seal change of utility. Work with coefficients of unknown move costs.
No player, label, position or time is generated here.
"""
import math
from itertools import product
import opinions20 as op
import cross20 as x
from evidence20 import *
# Arm ID is tip then single final judge. N denotes the network in the same trained fit.
roles={'H':'H','N':'Neural'}
duels=('HH-NH','HN-NN','HH-HN','NH-NN','HH-NN')
def plus(*dictionaries):
    out=defaultdict(float)
    for d in dictionaries:
        for k,v in d.items(): out[k]+=v
    return dict(out)
def times(q,d):return {k:q*v for k,v in d.items()}
def unit(m):return {m:1.}
def sub(n,o):return plus(n,times(-1,o))
def equal(n,o):
    e=sub(n,o)
    assert max(map(abs,e.values()),default=0)<1e-10,(n,o,e)
def cdf(t,mode):
    if mode=='long':return 0.
    if mode=='short':return 1.
    if mode=='16':return float(t>16.)
    return max(0.,min(1.,math.log(t,2)/6))
def analyze(old,new,clock):
    (a,u,m,r),(b,v,n,s)=old,new
    p,q,y,z=map(unit,[m,n,r,s])
    zero=0 if clock in ('long','short') else cdf(max(a,b),clock)
    area=1.-zero
    def pre(t):return max(0.,cdf(t,clock)-zero)
    f=pre(a+u)
    g=pre(b+v)
    meanPrice=(f+g)*.5
    priceTip=.5*(pre(b+u)-f+g-pre(a+v))
    priceJudge=.5*(pre(a+v)-f+g-pre(b+u))
    valueDifference=times(.5,sub(plus(p,q),plus(y,z)))
    effect={
        'fallback':times(meanPrice,sub(q,p)),
        'choice':times(area-meanPrice,sub(z,y)),
        'priorPrice':times(priceTip,valueDifference),
        'lastPrice':times(priceJudge,valueDifference)}
    effect['total']=plus(*effect.values())
    # A separate calculation by the move delivered at each clock.
    seq=[]
    if clock=='log':
        cuts=sorted(set([1.,64.]+[t for t in (a,b,a+u,b+v) if t>1 and t<64]))
        seq=[(math.sqrt(i*j),math.log(j/i)/math.log(64)) for i,j in zip(cuts,cuts[1:])]
    if clock=='16':seq=[(16,1.)]
    if clock in ('long','short'):
        direct=sub(z,y) if clock=='long' else sub(q,p)
        volume=1.
    else:
        direct={}
        volume=0.
        for t,w in seq:
            if t<a or t<b:continue
            volume+=w
            change=sub(unit(n if t<b+v else s),unit(m if t<a+u else r))
            direct=plus(direct,times(w,change))
    equal(direct,effect['total'])
    assert abs(area-volume)<1e-12
    return area,effect
def bounds(d,loss):
    exact=math.fsum(v*loss[k] for k,v in d.items() if k in loss)
    missing=[300*v for k,v in d.items() if k not in loss]
    return [exact+sum(min(q,0) for q in missing),exact+sum(max(q,0) for q in missing)]
def assign(c):
    answer={k:t['answer'] for k,t in c['force'].items()}
    if not all(answer.values()):return {}
    high=max(m['cp'] for m in answer.values())
    return {k:min(300,high-v['cp']) for k,v in answer.items()}
def d4(q):
    return next(z for z in q['arms'] if z['d']==4)
def arms(row):
    profiles={}
    for a,k in roles.items():
        z=row['advice'][k]
        m=z[0]['pv'][0]
        prior=mean(p['ns'] for p in z)/1e6
        for b,h in roles.items():
            t=h+'-'+k
            f=row['final'][t]
            assert f['first']==m
            elapsed=mean(ns for label,ns in row['cost'] if label==t)/1e6
            profiles[a+b]=(prior,elapsed,m,f['pv'][0])
    return profiles
def averages(rows):
    # Do not infer across individual decisions. Bounds here concern missing comparisons on a fixed sample.
    area=mean(r[0] for r in rows)
    out={'area':area,'cells':len(rows)}
    for tag in rows[0][1]:
        arr=[r[1][tag] for r in rows]
        lo=[q[0] for q in arr]
        hi=[q[1] for q in arr]
        assert all(b>=a and abs(b)<=300.0001 and abs(a)<=300.0001 for a,b in arr)
        gaps=[(a+b)/2 for a,b in arr if b-a<1e-9]
        # Approximate descriptive intervals for the two endpoints of the identified range.
        def avgSide(v):return uncertainty((r[2],r[3],x) for r,x in zip(rows,v))
        out[tag]=dict(mean=[mean(lo),mean(hi)],definiteBetter=sum(b< -1.e-9 for b in hi),
                      definiteWorse=sum(a>1.e-9 for a in lo),exactCells=len(gaps))
        if tag=='total':out[tag]['diagnostic']=[avgSide(v)['interval'] for v in (lo,hi)]
    return out
def check():
    # Price only, same choices. Earlier completion may be harmful.
    l=(3.,15.,'good','bad');r=(4.,8.,'good','bad')
    e=analyze(l,r,'16')[1]
    assert bounds(e['total'],{'good':0,'bad':300})==[300]*2
    assert bounds(e['total'],{'bad':20})==[-280,20]
    assert bounds(analyze(l,l,'log')[1]['total'],{})==[0,0]
    rng=random.Random(3001)
    for t in range(400):
        arms0=[(rng.uniform(.01,30),rng.uniform(.1,70),rng.choice('abcd'),rng.choice('abcd')) for i in range(2)]
        data={s:rng.randrange(301) for s in 'ab'}
        for clock in ['log','16']:
            area,parts=analyze(*arms0,clock)
            for term in parts.values():
                lo,hi=bounds(term,data)
                possible=[bounds(term,dict(data,c=c,d=d))[0] for c,d in product([0,300],repeat=2)]
                assert abs(lo-min(possible))+abs(hi-max(possible))<1e-8
def report():
    pin(0);guard(False);check()
    root={}
    for a in ['test','rep']:
        rows={q['i']:[assign(c) for c in q['choice']] for q in op.blocks.read(op.opgroup(a))}
        assert len(rows)==200
        for s in range(6):
            for q in x.blocks.read(x.sets(a,s)):
                v=d4(q)
                f=q['fit'];assert f==x.FITS[s]
                root[a,q['i'],f]=arms(v),rows[q['i']]
    assert len(root)==2400
    out={}
    for level in range(2):
        sel={k:(arms0,labels[level]) for k,(arms0,labels) in root.items() if len(labels)>level}
        group=out[['low','high'][level]]={'n':len(sel)}
        for name in duels:
            a,b=name.split('-')
            d=group[name]={}
            for mode in ['short','long','log','16']:
                raw=[]
                for (label,i,f),(scenarios,loss) in sel.items():
                    area,parts=analyze(scenarios[a],scenarios[b],mode)
                    raw.append((area,{k:bounds(v,loss) for k,v in parts.items()},(label,i),f))
                d[mode]=averages(raw)
                d[mode]['bySample']={g:averages([r for r in raw if r[2][0]==g])['total']['mean'] for g in ['test','rep']}
    publish('utility.json',out)
    print('Verified common-ruler intervention, clock integrals and missing-move ranges',out['low']['n'],out['high']['n'])
if __name__=='__main__':report()
