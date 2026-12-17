"""Exploratory bounded contradiction. Find distinguishable individual rows that cannot both obtain a strict win."""
from train import *
from itertools import product
import build15 as cc
def normalize(r):
 s=1 if r['target']>0 else -1
 return tuple(s*x for x in r['r']['B'])
def maximizing(u):
 return [b+2*r*((x>0)-(x<0)) for b,r,x in zip(prior,radius,u)]
def support(u):return dot(prior,u)+sum(2*r*abs(x) for r,x in zip(radius,u))
def feasible(u,v):
 # Integer max-plus frontier. Keep best second score at each first score.
 h={0:0}
 for x,y,w,r in zip(u,v,prior,radius):
    if x==y==0:continue
    a={}
    for i,j in h.items():
        for t in range(w-2*r,w+2*r+1):
            k=i+t*x;a[k]=max(a.get(k,-10**9),j+t*y)
    h=a
 return max(min(i,j) for i,j in h.items())
def witness():
 rows={}
 for a in rd('selection.json')['long']:
    for z in records(a,'Stable')[0]:
        if not z.get('ok'):continue
        u=normalize(z)
        if support(u)<=0:continue
        if u not in rows or abs(z['target'])>abs(rows[u]['target']):rows[u]=z
 def rate(u,v):return min(abs(rows[u]['target']),abs(rows[v]['target']))
 # Opposite signed feature vectors first, independent threshold test.
 pairs=[(rate(u,v),u,v) for u in rows if (v:=tuple(-t for t in u)) in rows and v<u]
 best=max(pairs,default=None)
 # Generalize beyond exact negation via H-centered support, using sparse high-gap rows.
 bank=sorted(rows,key=lambda v:(-abs(rows[v]['target']),sum(map(abs,v))))[:1600]
 other=None
 for i,u in enumerate(bank):
    for v in bank[i+1:]:
        if other and rate(u,v)<=other[0]:break
        if dot(u,prior)+dot(v,prior)>1:continue
        diff=[x+y for x,y in zip(u,v)]
        if any(diff) and support(diff)<2:other=(rate(u,v),u,v)
 choices=[p for p in (best,other) if p]
 results=[]
 for val,u,v in choices:
    opt=feasible(u,v);assert opt<1
    vec=[prior,maximizing(u),maximizing(v)]
    assert dot(vec[1],u)>0 and dot(vec[2],v)>0
    t=dict(u=rows[u],v=rows[v],boxMaximum=support([j+k for j,k in zip(u,v)]),bestMinimum=opt,individual=[support(u),support(v)],models=vec,live=[])
    for i,w in enumerate(vec):
        if i:
            cc.out=base/'out/bounds18';cc.here=cc.out
            m='w'+str(len(results))+'p'+str(i);cc.emit(cc.out/m,w);h=cc.compile_one((m,False))
            c=Client(cc.out/'bin'/(m+'.exe'))
        else:c=Client(player17('H'));h=sha(player17('H'))
        with c:
            if not i:activate(c,'H')
            games=[]
            for a in [t['u'],t['v']]:
                z=a['r'];p=z['path'];q=query(c,p,'depth 3')
                obs=[last(query(c,p,'depth 3 searchmoves '+m)) for m in z['moves']]
                assert all(r['kind']=='cp' for r in obs)
                games.append(dict(move=q['move'],score=last(q)['score'],pv=[r['pv'] for r in obs],gap=obs[0]['score']-obs[1]['score'],fixed=dot(z['B'],w)))
                if not i:assert games[-1]['gap']==games[-1]['fixed']
        t['live'].append([h,games])
    results.append(t)
 print('patterns',len(rows),'opposites',len(pairs),'tested',len(results),flush=True)
 write18('results/certificate.json',dict(n=len(rows),opposites=len(pairs),cases=results))
if __name__=='__main__':witness()
