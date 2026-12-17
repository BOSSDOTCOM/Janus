"""Two finite E10 controls, ordered outcome partition and adaptive one-slot planner."""
import itertools as it, csv, sys
from functools import lru_cache
from pathlib import Path
dest=Path(sys.argv[1])
dest.mkdir(exist_ok=True)
assert __debug__

# All unlabeled partitions by restricted-growth strings. Query is x>=t.
def partitions(n,k,r=(0,)):
    if len(r)==n:
        yield r
        return
    for x in range(min(k,max(r)+2)):
        yield from partitions(n,k,r+(x,))
def assess(code,fees):
    cost=0
    for i,c in enumerate(code):
        support=[x for x,d in enumerate(code) if c==d]
        for t,fee in enumerate(fees,1):
            if min(support)<t<=max(support):cost+=fee
            else:assert (i>=t)==(min(support)>=t)
    return cost
with (dest/'partitions.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['fees','labels','candidates','minFallback','ties','chosen','uniformBins'])
 for fees in [(1,1,1,1,1),(1,9,1,2,1),(1,1,1,1,12)]:
    for k in [1,2,3,4,6]:
        z=[(assess(code,fees),code) for code in partitions(6,k)]
        price,choice=min(z)
        w.writerow(['.'.join(map(str,fees)),k,len(z),price,sum(v==price for v,c in z),''.join(map(str,choice)),assess([i*k//6 for i in range(6)],fees)])

# Each of six sites has two candidate replies, both sufficient unless flagged.
# A recomputed B can reveal a quiet refutation (hint) at the following site.
# This is synthetic, deterministic complete information about prices and outcomes.
# Only one certified answer can be kept, a hit need not be taken.
# state = next site, one stored fact or none, hint flag.
def solve(sites,cost,store,read,policy):
    @lru_cache(None)
    def dp(i,old,hint):
        if i==len(sites):return 0,''
        a,b=sites[i]
        move=b if hint else a
        miss=cost[move]
        opts=[]
        if move==old:
            v,t=dp(i+1,old,False)
            opts.append((read+v,'H'+t))
        if move!=old or policy=='free':
            for keep in (False,True):
                if policy=='latest' and not keep:continue
                if policy=='never' and keep:continue
                if policy=='cost' and (keep!=(old<0 or miss>=cost[old])):continue
                v,t=dp(i+1,move if keep else old,move==1)
                opts.append((miss+keep*store+v,('S' if keep else 'R')+t))
        return min(opts)
    value,tape=dp(0,-1,False)
    def simulate(tape):
        hint=False;old=-1;c=0;trace=''
        for (a,b),act in zip(sites,tape):
            move=b if hint else a
            trace+=str(move)
            if act=='H':
                if move!=old:return 10**9,trace
                hint=False;c+=read
            else:
                hint=move==1;c+=cost[move]
                if act=='S':old=move;c+=store
        return c,trace
    got,trace=simulate(tape)
    assert got==value
    if policy=='free':
        assert value==min(simulate(s)[0] for s in it.product('HRS',repeat=len(sites)))
    return value,tape,trace
with (dest/'adaptive.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['program','write','policy','cost','actions','requestTrace'])
    for sites in it.product([(1,1),(0,2),(2,0)],repeat=4):
        for fee in [0,2,6]:
            for pol in ['never','latest','cost','mandatory','free']:
                v,t,s=solve(((1,1),)+sites+( (0,2), ),[2,4,18],fee,1,pol)
                w.writerow(['.'.join(str(a)+str(b) for a,b in sites),fee,pol,v,t,s])
print('PASS 243 exact six-site planners versus 729 tapes each and restricted partitions')
