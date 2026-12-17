from functools import cache
from infer import width,number

# Roots indexed by (old summary, edit). Leaves give post-edit summary.
def plan(c,n):
    groups=[0]*(max(c)+1)
    ones=[0]*n
    for x,k in enumerate(c):
        groups[k]|=1<<x
        for i in range(n):
            if x>>i&1:
                ones[i]|=1<<x
    @cache
    def solve(s):
        k=c[(s&-s).bit_length()-1]
        if not s&~groups[k]:
            return 0,0,k
        best=None
        for i,mask in enumerate(ones):
            t=s&mask
            if not t or t==s:
                continue
            a,h,u=solve(s^t)
            b,j,v=solve(t)
            score=(a+b+s.bit_count(),1+max(h,j))
            if best is None or score<best[:2]:
                best=(*score,(i,u,v))
        return best
    roots=[]
    expected=worst=0
    nodes=set()
    def mark(t):
        if isinstance(t,tuple) and t not in nodes:
            nodes.add(t)
            mark(t[1])
            mark(t[2])
    for g in groups:
        row=[]
        for i,m in enumerate(ones):
            d=1<<i
            s=((g&m)>>d)|((g&~m)<<d)
            cost,h,t=solve(s)
            row.append(t)
            expected+=cost
            worst=max(worst,h)
            mark(t)
        roots.append(row)
    cells=solve.cache_info().currsize
    solve.cache_clear()
    return roots,expected,worst,len(nodes),cells

def interpret(tree,read):
    while isinstance(tree,(list,tuple)):
        tree=tree[1+read(tree[0])]
    return tree

def replay(c,n,roots):
    total=peak=0
    for x,k in enumerate(c):
        for i in range(n):
            z=x^(1<<i)
            seen=[]
            def read(j):
                assert 0<=j<n and j not in seen
                seen.append(j)
                return z>>j&1
            assert interpret(roots[k][i],read)==c[z]
            total+=len(seen)
            peak=max(peak,len(seen))
    return total,peak

def family(y,layers):
    n=width(y)
    for d,c in enumerate(layers):
        yield 'depth'+str(d),c
    for m in range(1<<n):
        yield 'mask'+str(m),number((v,x&m) for x,v in enumerate(y))
    for cuts in range(1<<(n-1)):
        blocks=[]
        start=0
        for j in range(1,n+1):
            if j==n or cuts>>(j-1)&1:
                blocks.append((1<<j)-(1<<start))
                start=j
        yield 'cuts'+str(cuts),number(tuple(y[x&m] for m in blocks) for x in range(len(y)))

def frontier(y,layers):
    n=width(y)
    seen=set()
    records=[]
    rejected=0
    winners={}
    for label,c in family(y,layers):
        if c in seen:
            continue
        seen.add(c)
        size=max(c)+1
        if len(set(zip(c,y)))!=size:
            rejected+=1
            continue
        roots,cost,peak,nodes,cells=plan(c,n)
        assert replay(c,n,roots)==(cost,peak)
        bits=(size-1).bit_length()
        records.append([label,bits,size,cost,peak,nodes,cells])
        score=(cost,peak,nodes,size)
        if bits not in winners or score<winners[bits][0]:
            winners[bits]=(score,dict(label=label,summary=c,roots=roots))
    pareto=[]
    best=float('inf')
    for bits,(score,p) in sorted(winners.items()):
        if score[0]<best:
            pareto.append(p)
            best=score[0]
    return dict(records=records,rejected=rejected,policies=pareto)
