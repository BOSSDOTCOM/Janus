"""Boolean gate interface, canonical ordered diagrams and algebraic decomposition."""
from time import perf_counter

class Gates:
    # Terminals 0,1. Inputs are nodes 2+i in declared bit order.
    def __init__(self,n):
        self.n=n
        self.x=list(range(2,n+2))
        self.ops=[]
        self.unique={}
        self.depth=[0]*(n+2)
        self.refs=0
    def op(self,kind,a,b):
        self.refs+=1
        a,b=sorted((a,b))
        key=kind,a,b
        if key not in self.unique:
            self.unique[key]=len(self.depth)
            self.ops.append(key)
            self.depth.append(1+max(self.depth[a],self.depth[b]))
        return self.unique[key]
    def AND(self,a,b):return self.op('&',a,b)
    def OR(self,a,b):return self.op('|',a,b)
    def XOR(self,a,b):return self.op('^',a,b)
    def NOT(self,a):return self.XOR(1,a)
    def apply(self,inputs,combine):
        v=[0,1,*inputs]
        for k,a,b in self.ops:v.append(combine(k,v[a],v[b]))
        return v
    def eval(self,x):
        return self.apply([(x>>i)&1 for i in range(self.n)],
                          lambda k,a,b:a&b if k=='&' else a|b if k=='|' else a^b)
    def slice(self,outs):
        seen=set()
        todo=list(outs)
        while todo:
            u=todo.pop()
            if u in seen:continue
            seen.add(u)
            if u>=self.n+2:todo.extend(self.ops[u-self.n-2][1:])
        return sorted(i for i,u in enumerate(self.x) if u in seen)

class BDD:
    def __init__(self,n,limit=200000):
        self.n=n
        self.limit=limit
        self.nodes=[(n,0,0),(n,1,1)]
        self.unique={}
        self.memo={}
        self.supports={0:0,1:0}
        self.x=[self.mk(i,0,1) for i in range(n)]
    def mk(self,i,a,b):
        if a==b:return a
        key=i,a,b
        if key not in self.unique:
            if len(self.unique)>=self.limit:raise OverflowError('diagram budget')
            self.unique[key]=len(self.nodes)
            self.nodes.append(key)
            self.supports[len(self.nodes)-1]=(1<<i)|self.supports[a]|self.supports[b]
        return self.unique[key]
    def op(self,k,a,b):
        if a>b:a,b=b,a
        if a==b:return 0 if k=='^' else a
        if a==0:return 0 if k=='&' else b
        if a==1 and k!='^':return b if k=='&' else 1
        key=k,a,b
        if key in self.memo:return self.memo[key]
        i,u,v=self.nodes[a]
        j,s,t=self.nodes[b]
        if i<j:s=t=b
        if i>j:u=v=a
        r=self.mk(min(i,j),self.op(k,u,s),self.op(k,v,t))
        self.memo[key]=r
        return r
    def OR(self,terms):
        z=0
        for a in terms:z=self.op('|',z,a)
        return z
    def diff(self,p,q):
        return self.OR(self.op('^',u,v) for u,v in zip(p,q))
    def sub(self,u,mapping):
        memo={0:0,1:1}
        def visit(t):
            if t not in memo:
                i,a,b=self.nodes[t]
                l,h=visit(a),visit(b)
                if i not in mapping:
                    # Substitution of later variables can introduce earlier ones.
                    if min(self.nodes[l][0],self.nodes[h][0])>i:
                        memo[t]=self.mk(i,l,h)
                        return memo[t]
                f=mapping.get(i,self.x[i])
                memo[t]=self.op('^',l,self.op('&',f,self.op('^',l,h)))
            return memo[t]
        return visit(u)
    def value(self,u,x,depth=None):
        tests=0
        while u>=2:
            if tests==depth:return 0,tests
            i,a,b=self.nodes[u]
            u=b if x&(1<<i) else a
            tests+=1
        return u,tests
    def sat(self,u):
        assert u
        x=0
        while u>=2:
            i,a,b=self.nodes[u]
            if a:u=a
            else:x|=1<<i;u=b
        return x
    def derivative(self,u,i):
        if not (self.supports[u]>>i)&1:return 0
        return self.op('^',self.sub(u,{i:0}),self.sub(u,{i:1}))

def refine_mask(b,roots,keep=0):
    # Independent copy with all omitted coordinates zeroed.
    trace=[]
    while True:
        omitted={i:0 for i in range(b.n) if not keep>>i&1}
        other=[b.sub(u,omitted) for u in roots]
        disagreement=b.diff(roots,other)
        if not disagreement:return keep,trace
        x=b.sat(disagreement)
        a=x&keep
        for i in omitted:
            z=a|(x&(1<<i))
            if any(b.value(u,a)[0]!=b.value(u,z)[0] for u in roots):
                trace.append([x,x&keep,a,z,i])
                keep|=1<<i
                break
            a=z
        else:raise AssertionError('bad witness')

def indices(m):
    while m:
        t=m&-m
        yield t.bit_length()-1
        m-=t

def blocks(b,roots):
    # Pairwise interaction iff another variable occurs in a first difference.
    adj=[0]*b.n
    used=0
    for u in roots:
        used|=b.supports[u]
        for i in indices(b.supports[u]):
            d=b.derivative(u,i)
            adj[i]|=b.supports[d]
    components=[]
    while used:
        todo=used&-used
        group=0
        while todo:
            t=todo&-todo
            group|=t
            todo=(todo|adj[t.bit_length()-1])&~group
        components.append(list(indices(group)))
        used&=~group
    return components,adj

def symbolic(g,obs,actions):
    b=BDD(g.n)
    v=g.apply(b.x,b.op)
    out=[v[j] for j in obs]
    status=[v[u] for u,_ in actions]
    transitions=[]
    exact=[]
    for (u,writes),valid in zip(actions,status):
        tx={i:b.op('^',b.x[i],b.op('&',valid,b.op('^',b.x[i],v[t])))
            for i,t in writes.items()}
        transitions.append(tx)
        exact.append(b.op('^',1,b.diff(out,[b.sub(j,tx) for j in out])))
    keep,trace=refine_mask(b,out)
    support=list(indices(keep))
    history=[]
    while True:
        roots=out+status+[t for m in transitions for i,t in m.items() if keep>>i&1]
        new,steps=refine_mask(b,roots,keep)
        history.append(steps)
        if keep==new:break
        keep=new
    deriv=[b.OR(b.derivative(u,i) for u in out) for i in range(g.n)]
    comp,adj=blocks(b,out)
    meta=dict(syntactic=g.slice(obs),support=support,closure=list(indices(keep)),
              projection_cex=trace,closure_cex=history,components=comp,adjacency=adj,
              gates=len(g.ops),references=g.refs,depth=max(g.depth),nodes=len(b.unique),
              output_roots=out,guard_roots=exact,derivative_roots=deriv)
    return b,meta
