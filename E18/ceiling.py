"""After evidence lock. Exact empirical upper bound with unconstrained sign lookup on purchased Stable pairs."""
from train import *
def ceiling():
 out={};s=rd('selection.json')
 for a in s['long']+['pooled']:
    cells=defaultdict(Counter);misses=Counter();magnitude=Counter();labels=0
    for t in (s['long'] if a=='pooled' else [a]):
        for v in records(t,'Stable')[0]:
            if not v.get('ok'):continue
            labels+=1
            z=tuple(v['r']['B']);sign=1 if v['target']>0 else -1;d=tuple(-i for i in z)
            cells[max(z,d)][sign if z>d else -sign]+=1
            if abs(v['target'])>=100:magnitude[max(z,d),sign if z>d else -sign]+=1
            if support(z,sign)<1:misses['box']+=1
    errors=sum(min(h[1],h[-1]) if any(z) else sum(h.values()) for z,h in cells.items())
    severe=sum(min(magnitude[z,1],magnitude[z,-1]) if any(z) else magnitude[z,1]+magnitude[z,-1] for z in cells)
    out[a]=dict(n=labels,unreachable=misses['box'],ambiguous=sum(min(h[1],h[-1])>0 for z,h in cells.items() if any(z)),
        strictErrorsAtLeast=errors,amongCapped100=severe,zero=sum(sum(h.values()) for z,h in cells.items() if not any(z)))
 print(out)
 write18('results/ceiling.json',out)
def support(z,s):
 return sum(max(s*x*(w-2*r),s*x*(w+2*r)) for x,w,r in zip(z,prior,radius))
if __name__=='__main__':ceiling()
