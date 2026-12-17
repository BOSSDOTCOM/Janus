"""Bounded phase 2B scaling. Run python scale.py from E2 on Windows."""
import time,sys,json,subprocess,csv,ctypes,statistics
from infer import spectrum,span,number,code,refine,machine
from rays import scan
now=time.perf_counter

def peak():
    # PROCESS_MEMORY_COUNTERS, Windows, high water including interpreter.
    from ctypes import c_size_t,c_uint32,c_void_p,byref,sizeof
    class Memory(ctypes.Structure):
        _fields_=[('cb',c_uint32),('faults',c_uint32),('maxws',c_size_t),('rest',c_size_t*7)]
    p=Memory()
    assert ctypes.windll.psapi.GetProcessMemoryInfo(c_void_p(-1),byref(p),sizeof(p))
    return p.maxws

def full(n):
    start=now()
    N=1<<n
    y=[scan(x,n) for x in range(N)]
    t=now()
    layers=refine(y)
    c=layers[-1]
    a=now()
    basis,s=spectrum(y)
    b=now()
    dec,u,g=machine(y,c)
    d=now()
    assert number(code(x,basis) for x in range(N))==c==number(x%(N//2) for x in range(N))
    for x,v in enumerate(y):
        assert dec[c[x]]==v==(((x&-x)*2-1) if x else N-1)
        for i in range(n):
            z=x^(1<<i)
            assert u[c[x]][i]==c[z] and g[c[x]][i]==(v==y[z])
    end=now()
    return dict(states=N,queries=N,edges=n*N,refinement_visits=n*N*len(layers),
        layer_ids=N*len(layers),max_signature_arity=n+1,rounds=len(layers),support=s,
        rank=len(basis),classes=len(dec),update_entries=n*len(dec),verification_edges=n*N,
        query_s=t-start,refine_s=a-t,walsh_s=b-a,emit_s=d-b,verify_s=end-d,total_s=end-start)

def structured(n):
    start=now()
    data=[(i,[int(x in (0,7)) for x in range(8)]) for i in range(0,n-2,2)]
    t=now()
    local=[(i,spectrum(y)[0]) for i,y in data]
    rows=[r<<i for i,base in local for r in base]
    basis=span(rows)
    a=now()
    # Every local code determines its output and each toggle's code increment.
    # Overlap leaves only global complement invisible.
    assert len(basis)==n-1 and all(r.bit_count()%2==0 for r in basis)
    for (i,y),(_,base) in zip(data,local):
        assert len(base)==2
        for x in range(8):
            assert bool(y[x])==((x&1)==((x>>1)&1)==(x>>2))
            for z in range(8):
                assert (code(x,base)==code(z,base)) == ((x^z) in (0,7))
            for j in range(3):
                assert code(x^(1<<j),base)==code(x,base)^code(1<<j,base)
    d=now()
    extra=0
    if n<=13:
        outputs=[sum(y[(x>>i)&7]<<(i//2) for i,y in data) for x in range(1<<n)]
        assert number(code(x,basis) for x in range(1<<n))==refine(outputs)[-1]
        extra=1<<n
    end=now()
    k=len(data)
    return dict(states=0,queries=k*8,edges=0,local_tables=k,scope_indices=3*k,
                rows_before=len(rows),rank=len(basis),classes=1<<len(basis),
                verification_edges=24*k,extra_global_check_states=extra,
                query_s=t-start,walsh_span_s=a-t,verify_s=d-a,cross_s=end-d,total_s=end-start)

if __name__=='__main__':
    if len(sys.argv)>1:
        n=int(sys.argv[2])
        result=(full if sys.argv[1]=='full' else structured)(n)
        print(json.dumps(dict(result,peak_bytes=peak())))
    else:
        assert __debug__
        with open("scale.jsonl","w") as out:
            for kind,widths in [('full',[4,6,8,10,12,14]),('local',[5,9,13,33,65,129,257])]:
                for n in widths:
                    series=[]
                    for trial in range(3):
                        raw=subprocess.check_output([sys.executable,__file__,kind,str(n)],timeout=60)
                        r=json.loads(raw)
                        assert r["peak_bytes"]<=512*1024**2
                        print(json.dumps(dict(kind=kind,n=n,trial=trial,**r)),file=out,flush=True)
                        series.append(r)
                    print(kind,n,[(k,round(statistics.median(z[k] for z in series),6))
                                  for k in r if k.endswith('_s') or k in ('peak_bytes','rank','rounds')])
