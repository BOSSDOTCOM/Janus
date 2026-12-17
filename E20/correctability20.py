"""Two-way decomposition of local teacher imitation error. Read only existing scores."""
from suffixvalue20 import *
import math
def pilots():
    out=[]
    for a in ('pilot0','pilot1'):
        for name in ('N32','N64','N64K'):
            p=obj(f'pilot/{a}-{name}-d1-base-0.002/done.json')
            r=[]
            for j in ('1','6','pred'):
                x=p[j];v=x['all'];y=x['quiet']
                d=(v['mse']*v['n']-y['mse']*y['n'])/(v['n']-y['n'])
                r.append(dict(n=v['n'],quietN=y['n'],all=v['mse'],quiet=y['mse'],out=d,
                              tactical=x['tactical']['mse'],tacticalN=x['tactical']['n'],check=x['incheck']['mse']))
            l,m=r[-2:]
            good=l['quiet']-m['quiet'];bad=m['out']-l['out']
            f=y['n']/v['n']
            assert abs(-good*f+bad*(1-f)-(m['all']-l['all']))<1.e-10
            t=sum(x['opt_s'] for x in p['records'][6:])
            out.append(dict(training=a,name=name,epochs=r,optimizer=t,
                  deltaAll=(m['all']-l['all'])/t,deltaQuiet=-good/t,deltaOther=bad/t,
                  threshold=bad/(bad+good) if good*bad>0 else None))
    return out
def unit(z):
    return 1/(1+math.exp(-z/200))
def row(q,j,t):
    def gap(v):return (unit(v)-unit(y))**2
    y=q['labels'][t]['cp']
    s=q['branches']['.'][j]
    best=max((v[j] for k,v in q['branches'].items() if k!='.'),default=-32000)
    v=max(s,best)
    assert v==q['exact'][j]
    r=max(y,best)
    # Adversarial check: the root-only change can never increase absolute distance under monotone utilities.
    assert gap(r)<=gap(v)+1.e-15
    if best==-32000:assert r==y and s==v
    assert (v==r)==(s==y or best>=max(s,y))
    return dict(s=s,y=y,t=best if best>-32000 else None,v=v,r=r,
          diff=gap(s)-gap(v),start=gap(s),after=gap(v),minimum=gap(r),
          rescue=gap(v)-gap(r),slack=(best-s if best>-32000 else None))
def table(src,t,j):
    if not src:return dict(n=0)
    g=[row(q,j,t) for q in src]
    a=mean(v['after'] for v in g)
    scale=[((q['a'],q['i']),0,w['diff']) for q,w in zip(src,g,strict=True)]
    shifts=[((q['a'],q['i']),0,w['rescue']) for q,w in zip(src,g,strict=True)]
    return dict(n=len(src),roots=len({k for k,i,d in scale}),
        mse=mean(v['start'] for v in g),backed=a,left=mean(v['minimum'] for v in g),
        gain=mean(v['diff'] for v in g),removable=mean(v['rescue'] for v in g),
        rootBalanced=uncertainty(scale),removableRoot=uncertainty(shifts),
        quiet=sum(q['labels'][t]['quiet'] for q in src),noisy=sum(q['labels'][t]['noisy'] for q in src),
        check=sum(q['check'] for q in src),meanTactical=mean(len(q['branches'])-1 for q in src),
        exact=sum(u['s']==u['y'] for u in g),hasChoice=sum(u['t'] is not None for u in g),
        stands=sum(u['v']==u['s'] for u in g),ties=sum(u['t']==u['s'] for u in g),
        clipped=sum(u['v']==u['r'] and u['s']!=u['y'] for u in g),
        under=sum(u['s']<u['y'] for u in g),overshoot=sum(u['r']>u['y'] for u in g),
        helped=sum(u['diff']>0 for u in g),hurt=sum(u['diff']<0 for u in g),
        gain100=sum(abs(u['s']-u['y'])>=100>abs(u['v']-u['y']) for u in g),
        harm100=sum(abs(u['s']-u['y'])<100<=abs(u['v']-u['y']) for u in g))
def strata(rows,t):
    stand=lambda q:q['left']>0
    noisy=lambda q:q['labels'][t]['noisy']
    quiet=lambda q:q['labels'][t]['quiet']
    return {'all':rows,'stand':[q for q in rows if stand(q)],'exhausted':[q for q in rows if not stand(q)],
        'capture+':[q for q in rows if stand(q) and noisy(q)],
        'capture0':[q for q in rows if not stand(q) and noisy(q)],
        'quiet+':[q for q in rows if stand(q) and quiet(q)],
        'quiet0':[q for q in rows if not stand(q) and quiet(q)],
        'checked':[q for q in rows if q['check']],
        **{f'capture{r}':[q for q in rows if q['left']==r and noisy(q)] for r in range(1,5)}}
def summary(rows,t):
    src=sr.common(sr.available(rows,t))
    # Common selection is before censoring mate scores in the cp counterfactual.
    work=[q for q in src if q['labels'][t]['mate'] is None]
    results={}
    for name,data in strata(work,t).items():
        results[name]={k:table(data,t,j) for j,k in enumerate(movers)}
    return dict(events=len(src),nonmate=len(work),strata=results)
def cases(rows):
    rank=movers.index('Neural')
    samples=[]
    for q in rows:
        if q['left']<=0 or len(q['labels'])<2 or not all(z and z['mate'] is None and z['noisy'] for z in q['labels']):continue
        x,y=[row(q,rank,t) for t in [0,1]]
        scores={k:[row(q,j,t) for t in [0,1]] for j,k in enumerate(movers)}
        samples.append((min(x['diff'],y['diff']),max(x['diff'],y['diff']),dict(q,measurements=scores)))
    return dict(n=len(samples),helps=max(samples,key=lambda q:q[0])[-1],hurts=min(samples,key=lambda q:q[1])[-1])
def report():
    pin(0);guard(False)
    raw=[]
    for n,r in obj('verification/local-values.json')['index'].items():
        f=R/'verification/local'/n
        assert sha(f)==r['hash']
        raw.extend(read(f))
    out={k:[summary([r for r in raw if k=='both' or k==r['a']],t) for t in [0,1]] for k in ['test','rep','both']}
    old=obj('results/static.json')
    for k in out:
        for j,s in enumerate(out[k]):
            a=old[k]['strongLeaf' if j else 'leaf']['common']['any']
            assert a['n']==s['events'] and a['n']-a['mates']==s['nonmate']
    v=out['both'][0]
    print(v['events'],v['nonmate'],v['strata']['capture+']['Neural']['n'],'events, cp, stand-pat tactical',flush=True)
    out.update(cases=cases(raw),repeat=pilots())
    publish('correctability.json',out)
    print('PASS tactical consequences and validation mixture')
if __name__=='__main__':report()
