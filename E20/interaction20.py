"""Local non-additivity is distinct from usefulness. Only legal two-move interventions."""
from evidence20 import *
import corners20 as c
import static20 as st
def rectangle_scores(dev):
 union=st.unpack_union(dev);cells=groups([q for q in union if q['producer']=='corner'],lambda q:(q['a'],q['i']))
 fit='pilot0' if dev else c.DEMO
 view=c.View(fit)
 for role in (['choice'] if dev else c.ORD):
    for row in c.blocks.read(c.rectangle(role)):
        i=row['i'];c.checkcorn(role,i,row)
        q=c.derive(role,row,view)
        if 'scores' not in q:
            yield dict(i=i,a=role,found=False)
            continue
        q.update(a=role,found=True)
        r=sorted(cells[role,i],key=lambda x:x['slot'])
        assert [t['slot'] for t in r]==list(range(4)) and [t['pv'] for t in r]==[z['path'] for z in row['qs']]
        scores={}
        for key in r[0]['scores']:
            y={k:[z['scores'][key][k][0] for z in r] for k in c.OBS}
            v=y['MatchedLinear']
            assert max(map(abs,v))<26000 and not c.swap(v) and abs(c.delta(v))<=2
            assert abs(c.delta([t['scores'][key]['MatchedLinear'][1] for t in r]))<.01
            scores[key]=y
        assert q['scores']==scores[fit]
        q['fits']=scores
        yield q
def compare(z,t,k):
 if not z:return dict(n=0)
 o=Counter();effect=[];valid=[];strict=[];great=[];est=[];real=[]
 for q in z:
    obs=q['judge'][t]['scores']
    if q['judge'][t]['mate']:continue
    y=c.delta(obs)
    real.append(abs(y))
    clip=lambda a:max(-300,min(a,300))
    for a,v in q['fits'].items():
        x=c.delta(v[k])
        est.append(abs(x));r=(q['a'],q['i'])
        effect.append((r,a,abs(x-y)))
        valid.append((r,a,abs(clip(x)-clip(y))-abs(clip(y))))
        strict.append((r,a,abs(x-y)-abs(y)))
        great.append((r,a,(x>0)-(x<0)==(y>0)-(y<0) and y!=0))
        for bound in [1,10]:
            p=c.swap(v[k],bound);s=c.swap(obs,bound)
            o[str(bound)+'model']+=bool(p)
            o[str(bound)+'teacher']+=bool(s)
            o[str(bound)+'both']+=bool(p*s)
            o[str(bound)+'aligned']+=bool(s and p==s)
 return dict(n=len(real),comparisons=len(est),swaps=o,absolute=dist(est),teacher=dist(real),mae=uncertainty(effect),deltaMAE=uncertainty(strict),
    deltaClippedMAE=uncertainty(valid),sameSign=uncertainty(great))
def report(z):
 found=[v for v in z if v['found']]
 if not found:return dict(n=0)
 out=dict(n=len(z),rectangles=len(found))
 def roster(kept):
    t={}
    for k in c.OBS:
        w=[u[k] for q in kept for u in q['fits'].values()]
        t[k]=dict(absolute=dist(abs(c.delta(v)) for v in w),large=sum(abs(c.delta(v))>2 for v in w),swaps=sum(c.swap(v)!=0 for v in w),
            active=sum(c.swap(v,10)!=0 for v in w),cases=sum(any(c.swap(x[k]) for x in q['fits'].values()) for q in kept),n=len(w))
    return t
 out['models']=roster(found)
 out['demo']=roster([dict(q,fits={'demo':q['scores']}) for q in found])
 terms={}
 for p in ['inside','cross','round','clipped','unclipped']:
    terms[p]=dist(abs(q['proof']['raw'].get(p,0))/(65536*(128 if p in ['clipped','unclipped'] else 1)) for q in found)
 terms['crossN']=mean(q['proof']['raw'].get('crossN',0) for q in found)
 out['demoTerms']=terms
 for j,budget in enumerate(['low','high']):
    q=[v for v in found if len(v['judge'])>j and v['judge'][j]]
    out[budget]={label:{k:compare(rows,j,k) for k in c.OBS} for label,rows in [('all',q),('quiet',[v for v in q if v['judge'][j]['quiet']])]}
    if j:
        both=[w for w in q if w['judge'][0]]
        out['sameLow']={k:compare(both,0,k) for k in c.OBS}
        out['sameHigh']={k:compare(both,1,k) for k in c.OBS}
 return out
def evaluate(dev=False):
 pin(0);guard(dev);data=list(rectangle_scores(dev))
 z={g:report(t) for g,t in sets(dev,data).items() if t}
 print({k:v['rectangles'] for k,v in z.items()})
 publish('rectangle-witnesses.z',data,dev)
 publish('rectangles.json',z,dev)
if __name__=='__main__':evaluate('trial' in sys.argv)
