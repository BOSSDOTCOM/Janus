from buy19 import *
import build15 as cc
from concurrent.futures import ThreadPoolExecutor
cc.here=R
cc.out=base/'out/p19/build'

def prepare(validation=False):
 ids={};seen={tuple(prior):'H'};models={}
 task='validation' if validation else 'core'
 prefix='v' if validation else ''
 for a in (['v1','v2'] if validation else read19('selection.json')['fits']):
    ids[a]={}
    def add(k,w):
        m=a+k
        if tuple(w) not in seen:seen[tuple(w)]=m;models[m]=w
        ids[a][k]=seen[tuple(w)]
    for k in policies if validation else arms:
        rows,fs=unpack(task,a,k)
        # deploy timed endpoints and one explanatory leave-group-out per run
        add(k,fs[-1]['w'])
        if k=='Revisit':add('Delete',collect.fit([z for z in rows if z.get('ok') and 'extra' not in z]))
 save19(prefix+'models.json',models);save19(prefix+'map.json',ids)
 print(task,len(models),flush=True)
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
            target=R/'source'/m/f.name
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():assert target.read_bytes()==f.read_bytes()
            else:target.write_bytes(f.read_bytes())
 jobs=[(m,p) for m in models for p in ([True] if portable else [False])]
 start=time.perf_counter()
 with ThreadPoolExecutor(4) as pool:items=list(pool.map(task,jobs))
 file='built/'+name+'.json'
 if (R/file).exists():
    assert [t[:3] for t in items]==[t[:3] for t in read19(file)['items']]
 else:save19(file,dict(items=items,elapsed=time.perf_counter()-start))
 print(name,len(items),'verified',time.perf_counter()-start,flush=True)


if __name__=='__main__':
 for op in sys.argv[1:]:
    if op in ('prepare','vprepare'):prepare(op[0]=='v')
    else:build(op,read19(('v' if op=='vbuild' else '')+'models.json'),op=='portable')
