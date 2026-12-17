"""Explanatory only. Subtract a rank-one contribution in exact integer arithmetic."""
from buy19 import *
def gram(X):
 v=list(zip(*(r['B']+[r['target']] for r in X)))
 return [[dot(c,z) for z in v] for c in v]
def minus(G,r):
 v=r['B']+[r['target']]
 return [[x-u*b for x,b in zip(w,v)] for u,w in zip(v,G)]
def solve(G):
 w=prior+[-1]
 for _ in range(10):
    for j in U:
        col=G[j];r=radius[j];a=col[j]*r*r+2025
        b=(col[j]*w[j]-dot(col,w))*r*r+2025*prior[j]
        w[j]=min(prior[j]+2*r,max(prior[j]-2*r,w[j]+round(Fraction(b-w[j]*a,a))))
 return w[:-1]
def main():
 out={};ws=read19('models.json')|dict(H=prior)
 for a,names in read19('map.json').items():
    data=[z for z in unpack('core',a,'Revisit')[0] if z.get('ok')]
    G=gram(data);w=solve(G);bare=ws[names['Delete']]
    assert w==ws[names['Revisit']]
    reduced=[z for z in data if 'extra' not in z];T=gram(reduced);assert solve(T)==bare
    out[a]=[]
    for z in data:
        if 'extra' not in z:continue
        v=solve(minus(G,z));u=solve([[b+c for b,c in zip(d,e)] for d,e in zip(T,gram([z]))])
        margin=lambda weights:dot(z['B'],weights)*(1 if z['target']>0 else -1)
        out[a].append(dict(i=z['i'],alone=u!=bare,individual=w!=v,collective=w!=bare,direct=margin(w)-margin(v),total=margin(w)-margin(bare)))
 save19('results/removal.json',out)
if __name__=='__main__':main()
