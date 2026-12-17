"""Extra exploratory timer. The archived value source controls questions and answers."""
from free20 import *
from build20 import generate,replace
from evidence20 import uncertainty,mean,publish,guard,ratio
import build15
exe=O/'tape'/'diagnostic.exe'
modes=['H','Neural','Additive','tape','repeat','plain']
def compile():
    pin(0)
    d=exe.parent
    build15.emit(d,build15.prior)
    assert sha(d/'weights.h')==sha(O/'diagnostic-H/weights.h')
    generate(d,experiment=True)
    src=(d/'play.h').read_text()
    start=src.index('using Network=')
    end=src.index('struct Trace {',start)
    src='#include "linear.h"\n'+src[:start]+'#include "tape20.h"\n'+src[end:]
    src=replace(src,'template<bool Inspect> class Worker {','template<bool Inspect,class Evaluator> class Worker {')
    (d/'play.h').write_bytes(src.encode())
    (d/'main.cpp').write_bytes((R/'tape20.cpp').read_bytes())
    build(d/'main.cpp',exe,'-I'+str(d),'-lbcrypt')
    put('verification/tape-build.json',dict(exe=sha(exe),source=sha(d/'play.h'),prior=sha(d/'weights.h')))
    print('compiled',sha(exe))
class Recorder:
    def __init__(self,fit):
        assert sha(exe)==obj('verification/tape-build.json')['exe']
        args=[exe]
        for k in ['Neural','Additive']:
            path=file(fit,k)
            args.extend([path,model(path).id])
        self.p=sp.Popen(args,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
        self.h=json.loads(self.p.stdout.readline())
    def __enter__(self):return self
    def __exit__(self,*etc):
        self.p.stdin.close();assert self.p.wait(20)==0
    def get(self,p,i):
        self.p.stdin.write(' '.join([str(40400+31*i),*p])+'\n');self.p.stdin.flush()
        q=self.p.stdout.readline()
        assert q,(i,self.p.poll())
        return dict(i=i,layout=self.h,**json.loads(q))
def name(a):return 'tape-'+a
def base(a):
    z={}
    for r in blocks.read(sets(a,0)):
        d=next(q for q in r['arms'] if q['d']==4)
        z[r['i']]=[d['final'][k+'-none'] for k in modes[:3]]
    return z
def validate_cell(i,r,x):
    assert i==r['i'] and sorted(v['key'] for v in r['origins'])==[0,1,2]
    for rec in r['origins']:
        k=rec['key']
        assert all(rec[y]==x[i][k][y] for y in ['n','score','pv','evals'])
        assert rec['scores'][k]==[0,0]
        assert all(u>=0 and 0<=n<=rec['evals'] and u>=n for n,u in rec['scores'])
        t=rec['prices']
        assert len(t)==12 and all(p>0 for _,p in t)
        z=[v for v,g in t]
        assert sorted(z[:6])==list(range(6)) and z==z[::-1]
def collect(a,fit):
    x=base(a)
    rng=random.Random(4760+len(a));ix=indices(a);rng.shuffle(ix)
    with Recorder(fit) as c:
        c.get(['e2e4'],101)
        start=clock()
        for j in range(0,len(ix),10):
            blocks.execute(name(a),f'{j:03}',ix[j:j+10],lambda i:c.get(roots(a)[i]['path'],i),lambda k,r:validate_cell(k,r,x))
            print(a,j,len(ix),round(clock()-start,3),flush=True)
def check(a):
    x=base(a)
    counts=Counter()
    with Recorder('pilot0' if a==DEVELOP else DEMO) as e:
        for r in blocks.read(name(a)):
            i=r['i']
            validate_cell(i,r,x)
            v=e.get(roots(a)[i]['path'],i)
            validate_cell(i,v,x)
            for s in (r,v):
                for g in s['origins']:g['prices']=[p for p,t in g['prices']]
            assert v==r
            counts[i]+=1
    assert counts==Counter(indices(a))
    print('PASS all static scores and shadow prices controlled',a,len(counts))
def practice():
    pin(0)
    collect(DEVELOP,'pilot0')
    check(DEVELOP)
def run():
    authorized();pin(4)
    start=clock()
    for a in ORD:
        collect(a,DEMO)
        assert clock()-start<720
def repeat():
    pin(0)
    for a in ORD:check(a)
if __name__=='__main__':
    for op in sys.argv[1:]:globals()[op]()
