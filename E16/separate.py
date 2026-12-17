"""Offline rational observation-space certificate. All inputs come through a caller's feature and comparison functions."""
from fractions import Fraction as Q
import math
def rows(objects,feature,pairs):
 for a,b in pairs(objects):
    left,right=map(feature,(a,b))
    assert len(left)==len(right)
    yield [x-y for x,y in zip(left,right)]
def space(X):
 d=len(X[0]);piv={};indices=[]
 for k,row in enumerate(X):
    if len(piv)==d:break
    v=list(map(Q,row))
    for j,u in piv.items():
        if v[j]:v=[a-v[j]*b for a,b in zip(v,u)]
    if any(v):
        j=next(i for i,x in enumerate(v) if x)
        v=[x/v[j] for x in v]
        piv[j]=v;indices.append(k)
 null=[]
 for j in sorted(set(range(d))-piv.keys()):
    w=[0]*d;w[j]=1
    for i,u in reversed(piv.items()):w[i]=-sum(a*b for a,b in zip(u,w))
    r=math.lcm(*(x.denominator for x in w))
    null.append([int(r*x) for x in w])
 zeros=[i for i,c in enumerate(zip(*X)) if not any(c)]
 assert all(sum(a*b for a,b in zip(row,w))==0 for row in X for w in null)
 return dict(rank=len(piv),basis=indices,zeros=zeros,null=null)
def buy(X,menu):
 s=space(X)
 decisions=[]
 for cost,key,v in sorted(menu):
    if len(s['null'])==0:break
    for u in s['null']:
        value=sum(i*j for i,j in zip(u,v))
        if value:
            decisions.append([cost,key,u,value])
            X=X+[v];s=space(X)
            break
 return decisions,s
def proximity(X):
 # Uncentered normalized distance from each visible coordinate to span of others.
 cols=list(zip(*X));out=[]
 def norm(c):return math.sqrt(sum(x*x for x in c))
 def residual(c):
    for u in basis:
        a=sum(x*y for x,y in zip(u,c))
        c=[x-a*y for x,y in zip(c,u)]
    return c
 for i,x in enumerate(cols):
    basis=[]
    for j,y in enumerate(cols):
        if i==j:continue
        u=residual(y);n=norm(u)
        if n>1e-8:basis.append([v/n for v in u])
    out.append(norm(residual(x))/norm(x) if norm(x) else None)
 return out
