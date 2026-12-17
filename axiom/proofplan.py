"""Enumerate legal queries for an exact two-level game. Synthetic, no chess labels."""
from itertools import product
from functools import lru_cache
import csv,json,sys,time
from pathlib import Path
assert __debug__
worlds=list(product(range(3),repeat=4))
def outputs(w,level):
    v=max(min(w[:2]),min(w[2:]))
    out=set()
    for j in (0,1):
        if min(w[2*j:2*j+2])!=v:continue
        for k in (0,1):
            if w[2*j+k]==v:
                out.add((j,) if level=='move' else (v,) if level=='score' else (v,j,k))
    return out
def solve(level,kind,prob,prices,fee):
    # fixed integer masses. No conditioning by floating point division.
    weights=[1]*len(worlds)
    for j,w in enumerate(worlds):
        for i,x in enumerate(w):weights[j]*=prob[i][x]
    valid=[outputs(w,level) for w in worlds]
    def split(i,t,x):return x if not t else int(x>=t)
    def legal(i,idx,last):
        if kind!='finish' or last<0 or i//2==last:return True
        a,b=last*2,last*2+1
        return any(len({worlds[k][a+r] for k in idx})==1 and
                   all(worlds[k][a+r]<=worlds[k][b-r] for k in idx) for r in [0,1])
    @lru_cache(None)
    def plan(idx,last):
        ok=set.intersection(*(valid[k] for k in idx))
        if ok:return (0,('emit',)+min(ok),{})
        weight=sum(weights[k] for k in idx)
        best=None
        for i,t in product(range(4),range(1 if kind=='exact' else 3)):
            if not legal(i,idx,last):continue
            branches={}
            for k in idx:
                y=split(i,t,worlds[k][i])
                branches.setdefault(y,[]).append(k)
            if len(branches)==1:continue
            kids={k:plan(tuple(v),i//2 if kind=='finish' else -1) for k,v in branches.items()}
            cost=weight*prices[i]*(1 if t else fee)+sum(x[0] for x in kids.values())
            if best is None or cost<best[0]:best=(cost,(i,t),kids)
        assert best is not None
        return best
    tree=plan(tuple(range(len(worlds))),-1)
    paid=flips=0;worst=0
    for w,mass in zip(worlds,weights):
        p=tree;bill=0;history=[]
        while p[2]:
            i,t=p[1]
            bill+=prices[i]*(fee if t==0 else 1)
            history.append(i//2)
            p=p[2][int(w[i]>=t) if t else w[i]]
        # Check final decisions independently by direct two-ply scalar arithmetic.
        x,y=min(w[0],w[1]),min(w[2],w[3])
        ans=p[1][1:]
        if level=='line':
            v,j,k=ans
            assert v==max(x,y)==(x,y)[j]==w[2*j+k]
        elif level=='score':assert ans==(max(x,y),)
        else:assert (x,y)[ans[0]]==max(x,y)
        paid+=mass*bill;worst=max(bill,worst)
        flips+=int(sum(a!=b for a,b in zip(history,history[1:]))>=2)
    assert paid==tree[0]
    cache=plan.cache_info().currsize
    plan.cache_clear()
    return (paid,sum(weights),paid/sum(weights),worst,flips,cache),tree
def main(out):
 out.mkdir(exist_ok=True)
 start=time.perf_counter()
 with (out/'prices.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['population','exactCost','answer','choices','paid','mass','mean','max','returns','states'])
    for case,priors,prices in [('uniform',[(1,1,1)]*4,[1]*4),('unequal',[(1,1,1)]*4,[1,8,1,8]),('skew',[(1,3,6),(3,2,1),(2,2,1),(1,2,3)],[1,6,2,4])]:
        for fee in (1,2,3):
            for level,kind in [('move','free'),('score','free'),('line','exact'),('line','finish'),('line','free')]:
                v,tree=solve(level,kind,priors,prices,fee)
                w.writerow([case,fee,level,kind,*v])
                if kind=='free' and level=='line':
                    (out/(case+str(fee)+'.json')).write_text(json.dumps(tree,separators=(',',':')))
 print('verified 45 programs x 81 worlds',round(time.perf_counter()-start,3),'s')
if __name__=='__main__':main(Path(sys.argv[1]))
