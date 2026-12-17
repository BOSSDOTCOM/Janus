"""Generate an additive attack-count layout and multiconsumer reduction code."""
import itertools as it,random,time,json
from pathlib import Path
start=time.perf_counter()
rng=random.Random(515087)
def ray(f,s,x):
    a=0
    for dx,dy in ([(1,1),(-1,1),(1,-1),(-1,-1)] if f else [(0,1),(1,0),(-1,0),(0,-1)]):
        i=s
        while True:
            j=i+dy*8+dx
            if not 0<=j<64 or abs(j%8-i%8)>1:break
            a|=1<<j
            if x>>j&1:break
            i=j
    return a
def deposit(x,bits):return sum(1<<v for i,v in enumerate(bits) if x>>i&1)
def partitions(a):
    if not a:yield [];return
    for p in partitions(a[1:]):
        yield [a[0]]+p
        for j,v in enumerate(p):yield p[:j]+[v|a[0]]+p[j+1:]
def infer(b,y):
    # Only anonymous scalar truth rows and raw input identifiers here.
    bits=[1<<i for i in range(len(b))]
    adj={i:{i} for i in bits}
    for i,j in it.combinations(bits,2):
        if any(v+y[x^i^j]!=y[x^i]+y[x^j] for x,v in enumerate(y) if not x&(i|j)):
            adj[i].add(j);adj[j].add(i)
    groups=[]
    while adj:
        q={next(iter(adj))};done=set()
        while q:
            i=q.pop();done.add(i);q|=adj.pop(i)-done
        groups.append(sum(done))
    opts=[sorted(bits) for bits in partitions(groups) if sum(2**k.bit_count() for k in bits)<=128]
    assert opts
    # Handled by a pair of PEXTs if feasible. Random control has the same constraints.
    best=min(opts,key=lambda t:(len(t),sum(2**k.bit_count() for k in t),t))
    rand=rng.choice(opts)
    for p in (best,rand):
        assert all(y[0]+sum(y[x&g]-y[0] for g in p)==v for x,v in enumerate(y))
    return dict(groups=[deposit(i,b) for i in groups],count=len(opts),auto=[deposit(i,b) for i in best],random=[deposit(i,b) for i in rand])
out=[]
for f,s in it.product(range(2),range(64)):
    b=[i for i in range(64) if ray(f,s,1<<i)!=ray(f,s,0)]
    y=[ray(f,s,deposit(x,b)).bit_count() for x in range(1<<len(b))]
    out.append(infer(b,y))
print('additive design s',time.perf_counter()-start)
header=''
for k in ['auto','random']:
    assert max(len(r[k]) for r in out)<=4
    header+='static constexpr uint64_t '+k+'plan[128][4]={\n'+',\n'.join('{'+','.join(str(v)+'ull' for v in row[k])+'}' for row in out)+'};\n'
    print(k,'bytes',sum(1<<g.bit_count() for r in out for g in r[k]),'probes',sum(len(r[k]) for r in out))
# Search linear combinations of reductions on disjoint target labels (empty, friendly, enemy).
# Desired expressions are declared as sets. Compute on one attack bitboard.
def fusion(req):
    want=[7]+([5] if req&1 else [])+([4] if req&2 else [])
    options=[]
    for m in range(1,len(want)+1):
        for basis in it.combinations(range(1,8),m):
            lookup={}
            for coef in sorted(it.product(range(-1,2),repeat=m),key=lambda x:sum(map(abs,x))):
                v=tuple(sum(c*((b>>j)&1) for c,b in zip(coef,basis)) for j in range(3))
                if all(a in (0,1) for a in v):lookup.setdefault(sum(a<<j for j,a in enumerate(v)),coef)
            if all(w in lookup for w in want):
                q=[lookup[w] for w in want]
                price=m*4+sum(b!=7 for b in basis)+sum(sum(map(abs,t))-1 for t in q)
                options.append((price,basis,q))
    price,basis,q=min(options)
    expr={1:'~(own|opp)',2:'own',3:'~opp',4:'opp',5:'~own',6:'(own|opp)'}
    defs=''.join('int c%d=std::popcount(a%s);'%(j,'' if b==7 else '&'+expr[b]) for j,b in enumerate(basis))
    terms=[''.join('%+d*c%d'%(v,j) for j,v in enumerate(row) if v) for row in q]
    body='if constexpr(R==%d){'%req+defs+'return {'+','.join(terms[want.index(t)] if t in want else '0' for t in [7,5,4])+'};}\n'
    return body,dict(options=len(options),basis=basis,coef=q,price=price)
forms=[]
header+='template<int R> inline Tot emit(uint64_t a,uint64_t own,uint64_t opp){\n'
for r in range(4):
    body,rec=fusion(r);forms.append(rec);header+=body
header+='}\n'
# Each consumer supplies a keyed source operation, lane domain and destination predicate.
# Fuse only equal domains and source expressions. No commutation across different boards.
spec=[(('side','family','source'),('slide','f','s','o'),7),
      (('side','family','source'),('slide','f','s','o'),5),
      (('side','family','source'),('slide','f','s','o'),4)]
def group(program):
    groups={}
    for domain,key,subset in program:groups.setdefault((domain,key),[]).append(subset)
    return groups
fusion_groups=group(spec)
assert len(fusion_groups)==1
assert len(group(spec+[(spec[0][0],('slide','f','s','parent'),7)]))==2
header+='template<int R> inline Tot combined(int f,int s,uint64_t o,uint64_t own,uint64_t opp){\n'
for (_,op),labels in fusion_groups.items():
    assert labels==[7,5,4] and op[0]=='slide'
    header+='return emit<R>(core::slide('+','.join(op[1:])+'),own,opp);\n'
header+='}\n'
Path('plans.h').write_text(header)
Path('plans.json').write_text(json.dumps(dict(factors=out,fusion=forms,spec=spec,unique_lookups=len(fusion_groups))))
print('total generation s',time.perf_counter()-start,forms)
