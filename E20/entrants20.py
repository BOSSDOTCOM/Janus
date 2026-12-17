"""Build, identify and verify the actual players. Player receipts are completed only after checks."""
from protect import *
sys.path.insert(0,str(R))
from challenge import stress_queries,corrupt
from parity import corpus,static_test,compile_checks,NeuralClient
from one20 import build_one
from qualify import pilot_exe
def binary(arm,portable=False):return player(arm,portable)
def package():
 pin(0);t=clock()
 p=contract();summary={}
 for k in kinds():
    fit=p[k]['name']
    for portable in [False,True]:
        q=deploy(fit,portable,p['policy'])
        f=binary(k,portable)
        put(f,q.read_bytes())
        if not portable and p['policy']==1:assert sha(f)==sha(pilot_exe(fit))
        summary[f.name]={'kind':fit,'length':f.stat().st_size,'sha':sha(q),'portable':portable}
        print(k,f.name,sha(f),round(clock()-t,2),flush=True)
 put('players/builds.json',dict(targets=summary,flags=FLAGS,machine=platform.machine(),compiler=sp.check_output(['clang++','--version']).decode().splitlines()[:3]))
def diagnostic():
 pin(0);t=clock()
 compile_checks()
 exe={}
 for p in range(5):
    q=neural(64,1,p)
    exe['neural-p'+str(p)]=sha(q)
    print(q.name,sha(q),round(clock()-t,2),flush=True)
 for k in [*kinds(),'H']:
    name=contract()[k]['name'] if k!='H' else 'H'
    q=build_one(name)
    exe['single-'+name]=sha(q)
    print(q.name,name,sha(q),round(clock()-t,2),flush=True)
 put('verification/binaries.json',exe)
def diagnosticpath(p):
 f=O/'nn'/f'w64b1p{p}.exe'
 assert sha(f)==obj('verification/binaries.json')['neural-p'+str(p)]
 return f
def entry(a,k,portable=False):return NeuralClient(binary(k,portable),out(a,k)/'model.jn')
def test_fit(a,old=False):
 f=R/'verification'/('pilot-checks.json' if old else 'checks-'+a+'.json')
 results={}
 for k in kinds():
    name=contract()[k]['name']
    m=picked(a,name) if old else out(a,k)/'model.jn'
    v=m.parent/'reference.bin'
    if not old:
        r=verify_fit(a,k)
        assert r['sha']==sha(m) and r['float']==sha(v)
    exes=[binary(k,p) for p in (False,True)]
    if k=='Neural':
        exes+=[diagnosticpath(i) for i in [0,2,3,4]]
    results[k]=dict(sha=sha(m),executables=[sha(e) for e in exes])
    if k=='Neural':
        audit_export(m,v)
        results[k]['state']=static_test(corpus(),m,True)
        if not old:
            assert hashlib.sha256(zlib.decompress((m.parent/'adam.z').read_bytes())).hexdigest()==r['state']
    else:
        q=model(m)
        # Reconstruct all translated and quantized parameters separately.
        y=struct.unpack('<%dd'%(17+len(q.delta)),v.read_bytes())
        scale=[1.5,5,6,16,4,24,24,18,18,5,22,7,16,12,4,8]
        prior=[2,6,5,18,2,28,29,-13,-10,7,26,-3,-16,-6,-3,-1]
        def quant(s):return (-1 if s<0 else 1)*math.floor(abs(s*64)+.5)
        assert q.w==tuple(quant(y[1+i]*s+prior[i]) if q.h else 0 for i,s in enumerate(scale))
        assert q.offset==quant(y[0]*30)
        assert q.delta==tuple(quant(t*(9 if i<768 else 4.5)) for i,t in enumerate(y[17:]))
    if old or a=='f00':
        results[k]['reject']=corrupt(exes[0],m) if k=='Neural' else wrongmodel(exes[0],m)
    results[k]['search']=stress_queries(exes,m,12 if a in ('pilot0','f00') else 6)
    # Deterministic prediction parity on independent, already exposed pilot inputs.
    work=O/'probe'/a/k;work.mkdir(exist_ok=True,parents=True)
    dst=work/'reader.jn';dst.write_bytes(m.read_bytes())
    meta=predict('sel',dst,v,name)
    results[k]['export']=meta
    raw=dst.with_suffix('.pred').read_bytes()
    x=model(m)
    # PV/nodes are validated by stress_queries and all evals consumed again below.
    assert meta['max']<20
    h=hashlib.sha256();n=0
    for i,(p,(flt,cp,_)) in enumerate(zip(paths('sel'),struct.iter_unpack('<fii',raw),strict=True)):
        if i%101!=19:continue
        b=board(p);assert x.run(b)[0]==x.run(b.mirror())[0]==cp
        h.update(struct.pack('<i',cp));n+=1
    results[k]['python']=dict(n=n,hash=h.hexdigest())
    if old:
        assert raw==(m.parent/'selection.bin').read_bytes()
        assert meta==obj(m.parent/'done.json')['pred']
    print(a,k,round(meta['mae'],4),results[k]['search']['sum_hits'],flush=True)
 put(f,results)
 return results
def wrongmodel(e,p):
 raw=p.read_bytes();d=O/'badadd.jn'
 report={}
 for k,s in [('short',raw[:-1]),('one bit',raw[:9]+bytes([raw[9]^1])+raw[10:]),('wrong',raw),('null',b'')]:
    d.write_bytes(s)
    u=sp.run([e,d]+(['a'*64] if k=='wrong' else []),input=b'uci\nquit\n',capture_output=True)
    assert u.returncode==2 and b'uciok' not in u.stdout
    report[k]=u.returncode
 return report
def preflight():
 pin(0)
 test_fit('pilot0',True)
def certify(offline=False):
 pin(0)
 for a in runs():
    if not offline and (R/f'verification/checks-{a}.json').exists():continue
    test_fit(a)
def seals():
 for a in runs():
    z=obj(f'verification/checks-{a}.json')
    for k in kinds():
        assert z[k]['sha']==verify_fit(a,k)['sha']
        assert z[k]['executables'][:2]==[sha(binary(k,p)) for p in [False,True]]
    assert z['Neural']['state']['edges']>200000
 launchlist()
if __name__=='__main__':
 for f in sys.argv[1:]:globals()[f]()
