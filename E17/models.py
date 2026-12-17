from collect17 import *
from fractions import Fraction
import build15 as cc
from concurrent.futures import ThreadPoolExecutor
cc.here=root17
cc.out=base/'out/e17'
standard=cc.header
terms=[(14,16),(13,17),(14,17)]
def rich(b,c):
 x,y=both(b,c)
 return [a-b for a,b in zip(x,y)]+[x[i]*x[j]-y[i]*y[j] for i,j in terms]
def expand(r):
 b=board(r['path'])
 def vector(t):
    q=b.copy(stack=False)
    for m in t['it']['pv']:q.push_uci(m)
    return rich(q,b.turn)
 y=collect.difference(list(map(vector,r['old'])))
 assert y[:18]==r['B']
 return y
def student(X,rich0=False,reg=False):
 offset=prior+([0]*3 if rich0 else [])
 scale=radius+([2,3,2] if rich0 else [])
 w=offset[:];e=[y-dot(v,w) for v,y in X]
 cols=list(zip(*[v for v,y in X]))
 for _ in range(10):
    for i,r in enumerate(scale):
        if not r:continue
        a=cols[i];penalty=Fraction(2025,r*r)*(Fraction(len(X),500) if reg else 1)
        step=round((dot(e,a)+penalty*(offset[i]-w[i]))/(dot(a,a)+penalty))
        h=max(offset[i]-2*r,min(offset[i]+2*r,w[i]+step))-w[i]
        w[i]+=h
        if h:e=[b-h*t for b,t in zip(e,a)]
 return w
def samples(a,k,task):
 rows,fs=packed('work' if task=='match' else task,a,'Shallow' if task=='match' else k)
 if task=='match':
    ev=events(task,a,k)
    fs=[dict(w=next(t['w'] for t in ev if t['event']=='fit'),n=180)]
    for t in rows:
        if t['lo']:
            hi=[z['value'] for z in ev if z['event']=='answer' and z['i']==t['i']]
            t['ok'],t['target']=target(k,t['lo'],hi)
 extra=task=='time' and k in ['Shallow','Axiom']
 if extra:
    for t in rows:
        if t.get('ok'):t['wide']=expand(t['r'])
 tag={'work':'Work','match':'Match','time':''}[task]
 for j,f in enumerate(fs):
    suffix='' if j+1==len(fs) else str(j+1)
    z=[t for t in rows[:f['n']] if t.get('ok')]
    X=[(t['r']['B'],t['target']) for t in z]
    yield tag+k+suffix,X,f['w']
    if extra:
        Y=[(t['wide'],t['target']) for t in z]
        yield 'Rich'+k+suffix,Y,student(Y,True)
        if not suffix:yield 'Reg'+k,X,student(X,False,True)
def allsets():
 for a in 'abc':
    for task in ['time','work','match']:
        for k in arms[3:] if task=='match' else arms:
            for label,X,w in samples(a,k,task):yield a,label,X,w
def prepare():
 names={a:{} for a in 'abc'};models={};seen={}
 for a,label,X,w in allsets():
    key=tuple(w)
    if key not in seen:seen[key]=a+label;models[a+label]=w
    names[a][label]=seen[key]
 put('models.json',models);put('map.json',names)
 print('compiled families',len(models),'indices',sum(map(len,names.values())),flush=True)
def header(w):
 s=standard(w[:18])
 if len(w)==18:return s
 assert len(w)==21 and all(abs(i)<=r for i,r in zip(w[18:],[4,6,4]))
 code="""
template<int C>inline int adjustment(const Board& b,U occ){
 using namespace core::geometry;
 auto a=b.bb[C],e=b.bb[1-C];
 int k=std::countr_zero(a[5]),r=(k^(C*56))/8,f=k%%8;
 int away=(f==3||f==4)+(r>0);
 int gaps=3;
 if(r<7) gaps-=std::popcount(a[0]&(U(7)<<(8*(k/8+(C?-1:1))+std::clamp(f,1,6)-1)));
 int heavy=std::min(4,std::popcount(e[3])+2*std::popcount(e[4]));
 U zone=king[k];
 int attack=0;
 for(U p=e[1];p;) attack+=bool(zone&knight[take(p)]);
 for(U p=e[2];p;) attack+=bool(zone&core::slide(1,take(p),occ));
 for(U p=e[3];p;) attack+=bool(zone&core::slide(0,take(p),occ));
 for(U p=e[4];p;){int i=take(p);attack+=bool(zone&(core::slide(0,i,occ)|core::slide(1,i,occ)));}
 return (%d)*gaps*attack+(%d)*away*heavy+(%d)*gaps*heavy;
}
"""%tuple(w[18:])
 return s.replace('template<bool X>inline int fast',code+'template<bool X>inline int fast').replace('-rest14<1,X>(b,occ);','-rest14<1,X>(b,occ)+adjustment<0>(b,occ)-adjustment<1>(b,occ);')
cc.header=header
def build(name,models,portable=False):
 def task(item):
    m,p=item
    start=time.perf_counter()
    h=cc.compile_one((m,p))
    return [m,p,h,1000*(time.perf_counter()-start)]
 for m,w in models.items():
    cc.emit(cc.out/m,w)
    for f in (cc.out/m).iterdir():
        if f.suffix in ('.cpp','.h'):
            target=root17/'source'/m/f.name
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():assert target.read_bytes()==f.read_bytes()
            else:target.write_bytes(f.read_bytes())
 jobs=[(m,p) for m in models for p in ([True] if portable else [False])]
 start=time.perf_counter()
 with ThreadPoolExecutor(4) as pool:items=list(pool.map(task,jobs))
 file='built/'+name+'.json'
 if (root17/file).exists():
    assert [t[:3] for t in items]==[t[:3] for t in read17(file)['items']]
 else:put(file,dict(items=items,elapsed=time.perf_counter()-start))
 print(name,len(items),'verified',time.perf_counter()-start,flush=True)

if __name__=='__main__':
 for op in sys.argv[1:]:
    if op=='prepare':prepare()
    else:build(op,read17('models.json'),op=='portable')
