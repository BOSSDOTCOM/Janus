from common16 import *
import build15 as cc
from concurrent.futures import ThreadPoolExecutor
cc.here=loc
cc.out=base/'out/e16'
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
            target=loc/'source'/m/f.name
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():assert target.read_bytes()==f.read_bytes()
            else:target.write_bytes(f.read_bytes())
 jobs=[(m,p) for m in models for p in ([True] if portable else [False])]
 start=time.perf_counter()
 with ThreadPoolExecutor(4) as pool:items=list(pool.map(task,jobs))
 file='built/'+name+'.json'
 if (loc/file).exists():
    assert [t[:3] for t in items]==[t[:3] for t in load(file)['items']]
 else:save(file,dict(items=items,elapsed=time.perf_counter()-start))
 print(name,len(items),'verified',time.perf_counter()-start,flush=True)
def partial(a):return load('partial/'+a+'.json')
def partials(seq):return {'mid'+a:partial(a) for a in seq}
if __name__=='__main__':
 for a in sys.argv[1:]:
    if a=='final':build(a,load('models.json'))
    elif a=='portable':build(a,{**partials(['policy',*'abc']),**load('models.json')},True)
    else:build(a,partials([a] if a=='policy' else a))
