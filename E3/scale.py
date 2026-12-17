"""Scaling: compare unpartitioned ROBDD learner, ANF proof and supplied local scopes."""
from logic import Gates,BDD,blocks,indices
from time import perf_counter as now
import ctypes,json,sys,subprocess
from pathlib import Path

def build(k,order):
    shared=order=='shared'
    n=6*k+2 if shared else 7*k+1
    g=Gates(n)
    sets=[]
    a,q,o,inv=g.AND,g.XOR,g.OR,g.NOT
    terms=[]
    for j in reversed(range(k)):
        if shared:scope=list(range(j*6,j*6+6))+[6*k]
        elif order=='stripe':scope=[j+i*k for i in range(7)]
        else:scope=list(range(j*7,j*7+7))
        sets.append(scope)
        x=[g.x[i] for i in scope]
        def hit(i):return a(x[i+1],inv(q(x[i],x[6])))
        for i in (0,2):
            term=o(hit(i),a(inv(o(x[i],x[i+1])),hit(4)))
            terms.append(term)
    # Regroup competing beams, rather than supplying the component boundaries.
    r=0
    for y in terms[::2]+terms[1::2]:
        r=q(r,y)
    dummy=g.x[-1]
    return g,o(a(r,dummy),a(r,inv(dummy))),sets

def check_poly(g,root):
    # Independent Boolean ring. A monomial is a frozenset of variable numbers.
    one={frozenset()}
    polys=[set(),one]+[{frozenset([i])} for i in range(g.n)]
    for kind,u,v in g.ops:
        l,r=polys[u],polys[v]
        t=set() if kind=='&' else l^r
        if kind!='^':
            for p in l:
                for h in r:
                    t.symmetric_difference_update([p|h])
        polys.append(t)
    p=polys[root]
    groups=[]
    adj=[set() for _ in range(g.n)]
    for term in p:
        if not term:continue
        for i in term:adj[i].update(term-{i})
        keep=[]
        new=set(term)
        for z in groups:
            if z&term:new.update(z)
            else:keep.append(z)
        groups=keep+[new]
    return sorted(sorted(t) for t in groups),[sum(1<<i for i in row) for row in adj],len(p),max(map(len,polys))

def local(scopes):
    # Verified local expression with given scopes. Compose row-wise by parity.
    adj={}
    for s in scopes:
        table=[]
        for x in range(128):
            a,b,c=x%4,x//4%4,x//16%4
            t=2+x//64
            table.append(int(((a or c)==t)!=((b or c)==t)))
        for i,u in enumerate(s):
            adj.setdefault(u,0)
            for j,v in enumerate(s):
                if i!=j and any(table[x]^table[x^1<<i]^table[x^1<<j]^table[x^1<<i^1<<j] for x in range(128)):
                    adj[u]|=1<<v
    return [adj[i] for i in range(len(adj))]+[0]
def peak():
    from ctypes import c_size_t,c_uint32,c_void_p,byref,sizeof
    class Memory(ctypes.Structure):
        _fields_=[('cb',c_uint32),('faults',c_uint32),('maxws',c_size_t),('rest',c_size_t*7)]
    p=Memory()
    assert ctypes.windll.psapi.GetProcessMemoryInfo(c_void_p(-1),byref(p),sizeof(p))
    return p.maxws

def trial(k,order):
    t=now()
    g,root,scopes=build(k,order)
    build_t=now()-t
    b=BDD(g.n)
    t=now()
    made=None
    comps=None
    try:
        f=g.apply(b.x,b.op)[root]
        made=now()
        comps,adj=blocks(b,[f])
    except OverflowError:
        pass
    end=now()
    expected,other,monos,peak_poly=check_poly(g,root)
    ver=now()
    if comps is not None:assert comps==expected and adj==other
    assert local(scopes)==other
    assist=now()
    brute=0
    if g.n<=15:
        brute=1<<g.n
        table=[g.eval(x)[root] for x in range(brute)]
        assert all(b.value(f,x)[0]==v for x,v in enumerate(table))
        for i in range(g.n):
            d=[v^table[x^1<<i] for x,v in enumerate(table)]
            assert any(d)==bool(b.supports[f]>>i&1)
            for j in range(i):
                assert any(h!=d[x^1<<j] for x,h in enumerate(d))==bool(other[i]>>j&1)
    out=dict(k=k,order=order,n=g.n,gates=len(g.ops),depth=g.depth[root],syntactic=len(g.slice([root])),
             graph_edges=sum(x.bit_count() for x in other)//2,groups=len(expected),
             width=max(map(len,expected)),monomials=monos,anf_peak=peak_poly,
             bdd_nodes=len(b.unique),apply_cache=len(b.memo),retained_raw=g.n-1,
             result='proved' if comps is not None else 'budget',peak_bytes=peak(),
             gate_s=build_t,compile_s=(made or end)-t,discover_s=None if made is None else end-made,
             verify_anf_s=ver-end,assisted_s=assist-ver,
             derivatives=g.n-1 if comps is not None else None,
             assisted_queries=128*k,global_check=brute,global_check_s=now()-assist)
    return out

if __name__=='__main__':
    if len(sys.argv)>1:print(json.dumps(trial(int(sys.argv[1]),sys.argv[2])))
    else:
        with open('scale.jsonl','w') as out:
            for order in ('group','stripe','shared'):
                for k in (1,2,4,8,16,32):
                    try:
                        d=json.loads(subprocess.check_output([sys.executable,__file__,str(k),order],timeout=30))
                    except subprocess.TimeoutExpired:
                        d=dict(k=k,order=order,result='timeout')
                    print(json.dumps(d),file=out,flush=True)
                    print(k,order,d['result'],d.get('bdd_nodes'),d.get('groups'),d.get('width'))
                    if d['result']!='proved':break
