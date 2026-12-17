from train import *
from arena18 import player18
import build15 as cc
from concurrent.futures import ThreadPoolExecutor
cc.here=root18
cc.out=base/'out/e18'
def prepare():
 from mechanisms import variants
 s=rd('selection.json');names={};seen={tuple(prior):'H'};models={};meta={}
 for a in s['fits']:
    names[a]={}
    def add(label,w):
        key=tuple(w)
        if key not in seen:seen[key]=a+label;models[a+label]=w
        names[a][label]=seen[key]
    corpus={}
    for k in ['Shallow','Stable']+(['Deep'] if a in s['long'] else []):
        rows,fs=records(a,k)
        for v in fs:add(k+str(v['deadline']//1000),v['w'])
        if a in s['long']:corpus[k]=(rows,fs)
    if corpus:
        extra,info=variants(corpus);meta[a]=info
        for key,w in extra.items():add(key,w)
 write18('map.json',names);write18('models.json',models);write18('controls.json',meta)
 print('names',sum(map(len,names.values())),len(models),flush=True)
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
            target=root18/'source'/m/f.name
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():assert target.read_bytes()==f.read_bytes()
            else:target.write_bytes(f.read_bytes())
 jobs=[(m,p) for m in models for p in ([True] if portable else [False])]
 start=time.perf_counter()
 with ThreadPoolExecutor(4) as pool:items=list(pool.map(task,jobs))
 file='built/'+name+'.json'
 if (root18/file).exists():
    assert [t[:3] for t in items]==[t[:3] for t in rd(file)['items']]
 else:write18(file,dict(items=items,elapsed=time.perf_counter()-start))
 print(name,len(items),'verified',time.perf_counter()-start,flush=True)

if __name__=='__main__':
 for op in sys.argv[1:]:
    if op=='prepare':prepare()
    else:build(op,rd('models.json'),op=='portable')
