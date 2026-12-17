"""Fit definitions. No protected outcomes read. All points in mover cp."""
from examples import *
from formats import export,model,Model
from traincheck import audit_export,sigm
from build20 import neural,additive
import struct
families=dict(N32=(32,1),N64=(64,1),N64K=(64,4),Linear1=(1,1),Linear4=(1,4),Terms=(2,0),Joint=(2,1))
def build_all():
 build('E20/predict.cpp',O/'predict.exe','-lbcrypt')
 build('E20/train.cpp',O/'train.exe')
 build('E20/add.cpp',O/'ridge.exe')
 compile_rows()
def deploy(name,portable=False,policy=1):
 w,b=families[name]
 return neural(w,b,policy,portable) if w>2 else additive(b,w==2 and 1 or 0,portable)
def metrics(readings):
 z=list(readings)
 if not z:return dict(n=0)
 e=[a-b for a,b in z]
 f=[sigm(a/200)-sigm(b/200) for a,b in z]
 return dict(n=len(e),mse=stats.fmean(x*x for x in f),bias=stats.fmean(f),mae=stats.fmean(abs(x) for x in e),rmse=math.sqrt(stats.fmean(x*x for x in e)),large=sum(abs(x)>=200 for x in e))
def predict(target,modelpath,rawpath,name,save=None):
 w,b=families[name];temp=modelpath.with_suffix('.pred')
 q=json.loads(sp.check_output([O/'predict.exe',O/(target+'.audit'),modelpath,rawpath,str(w),str(b),temp]))
 data=temp.read_bytes()
 if save:put(save,data)
 u=list(struct.iter_unpack('<fii',data));meta=(O/(target+'.meta')).read_bytes()
 assert len(u)*4==len(meta)
 for f in ['all','quiet','tactical','incheck','float','outcome']:
    x=[(a if f=='float' else t,(meta[4*i+3]-1) if f=='outcome' else v) for i,(a,t,v) in enumerate(u) if v!=32767 and (f!='quiet' or meta[4*i]) and (f!='tactical' or meta[4*i+1]) and (f!='incheck' or meta[4*i+2])]
    q[f]=metrics(x) if f!='outcome' else stats.fmean((sigm(a/200)-(v+1)/2)**2 for a,v in x)
 return q
def exposure(file):
 counts=Counter();z=0
 with file.open('rb') as f:
    for r in struct.iter_unpack('<32Hhh4B16h',f.read()):
        z+=1;counts.update(r[:r[34]])
 return dict(n=z,zero=768-len(counts),under50=sum(v<50 for v in counts.values()),max=max(counts.values()))
def runfit(a,name,seed,setting,steps,prefix,volume=0,source=None,valid=None):
 prefix.parent.mkdir(exist_ok=True,parents=True)
 w,b=families[name]
 source=source or (O/(a+'.train'));valid=valid or O/'sel.train'
 n=volume or source.stat().st_size//104
 if w>2:
    args=[O/'train.exe',source,valid,str(seed),str(w),str(b),str(n),str(steps),'512',str(setting),'.05',prefix]
    modelprefix=Path(str(prefix)+'-'+str(steps))
 else:
    args=[O/'ridge.exe',source,str(n),str(b),str(w-1),str(setting),str(steps),prefix]
    modelprefix=prefix
 t=clock()
 logs=sp.check_output(args,text=True).splitlines()
 raw=modelprefix.with_suffix('.raw' if w>2 else '.add')
 m=modelprefix.with_suffix('.jn');id=export(raw,m)
 v=modelprefix.with_suffix('.float' if w>2 else '.double')
 if w>2:audit_export(m,v)
 obs=dict(a=a,name=name,seed=seed,rate=setting,steps=steps,examples=n,id=id,sha=sha(m),float=sha(v),bytes=m.stat().st_size,seconds=clock()-t,
   records=list(map(json.loads,logs)) if w>2 else [list(map(float,s.split())) for s in logs])
 return obs,m,v
def fitpilot(args):
 a,name,div,setting,mode=args
 label=f'{a}-{name}-d{div}-{mode}-{setting}'
 out=R/'pilot'/label
 if (out/'done.json').exists():return obj(out/'done.json')
 folder=O/'pilot'/label
 prefix=folder/'run'
 f=O/(a+'.train')
 size=f.stat().st_size//104
 if mode=='shuffle':
    f=folder/'mix.train'
    folder.mkdir(exist_ok=True,parents=True)
    data=bytearray((O/(a+'.train')).read_bytes())
    cp=[data[k+64:k+66] for k in range(0,len(data),104)]
    random.Random(20220).shuffle(cp)
    for j,c in enumerate(cp):data[104*j+64:104*j+66]=c
    f.write_bytes(data)
 seed=201171+int(a[-1]);w,b=families[name]
 steps=12 if w>2 else 32
 obs,m,v=runfit(a,name,seed,setting,steps,prefix,size//div if div>1 else 0,source=f)
 obs.update(mode=mode,div=div)
 put(out/'model.jn',m.read_bytes())
 put(out/'reference.bin',v.read_bytes())
 obs['pred']=predict('sel',m,v,name,out/'selection.bin')
 if w>2:
    for j in [1,6]:
        t=Path(str(prefix)+'-'+str(j));tq=t.with_suffix('.jn');tf=t.with_suffix('.float')
        export(t.with_suffix('.raw'),tq);audit_export(tq,tf)
        obs[str(j)]=predict('sel',tq,tf,name)
 assert sha(out/'model.jn')==obs['sha']
 put(out/'done.json',obs)
 print(utc(),label,obs['seconds'],obs['pred']['all']['mse'],obs['pred']['quiet']['mse'],flush=True)
 return obs
def controls():
 meta=(O/'sel.meta').read_bytes()
 prior=[2,6,5,18,2,28,29,-13,-10,7,26,-3,-16,-6,-3,-1]
 t=(O/'sel.audit').read_bytes()
 data=[(q[32],q[33],sum(u*x for u,x in zip(prior,q[-16:])),meta[i*4]) for i,q in enumerate(struct.iter_unpack('<32Hhh4B16h',t)) if q[32]!=32767]
 y={}
 for k,f in dict(zero=lambda m,h:0,material=lambda m,h:m,H=lambda m,h:m+h).items():
    y[k]=dict(all=metrics((f(m,h),a) for a,m,h,c in data),quiet=metrics((f(m,h),a) for a,m,h,c in data if c))
 put('pilot/control.json',y)
 return y
def task(t):pin(t[-1]);return fitpilot(t[:-1])
def run():
 data=['pilot0','pilot1'];ctrl=controls()
 start=clock()
 records=[]
 with cf.ProcessPoolExecutor(4) as pool:
    def complete(tasks):
        ret=[]
        for j in range(0,len(tasks),4):
            ret.extend(pool.map(task,[(*u,2+2*i) for i,u in enumerate(tasks[j:j+4])]))
        records.extend(ret)
        return ret
    base=complete([(a,k,1,rate,'base') for k,(w,b) in families.items() for rate in ([.002] if w>2 else [.005,.08]) for a in data])
    redo=any(q['pred']['quiet']['mse']>=ctrl['material']['quiet']['mse'] or q['pred']['quiet']['mse']>1.03*q['6']['quiet']['mse'] for q in base if q['name'].startswith('N'))
    if redo:complete([(a,k,1,.001,'base') for k in ['N32','N64','N64K'] for a in data])
    rates=choose(records)
    put('pilot/rates.json',rates)
    complete([(a,k,d,rates[k],'curve') for k in families for a in data for d in [4,16]])
    complete([('pilot0',k,1,rates[k],'shuffle') for k in ['N64','Terms']])
 put('pilot/runtime.json',dict(elapsed=clock()-start))
def choose(recs):
 z=defaultdict(lambda:defaultdict(list))
 for r in recs:
    if r['mode']=='base':z[r['name']][r['rate']].append(r['pred']['quiet']['mse'])
 assert all(len(v)==2 for p in z.values() for v in p.values())
 return {k:min(t,key=lambda j:stats.mean(t[j])) for k,t in z.items()}
def picked(a,k):
 return R/'pilot'/f"{a}-{k}-d1-base-{obj('pilot/rates.json')[k]}"/'model.jn'
if __name__=='__main__':
 if sys.argv[1]=='compile':build_all()
 if sys.argv[1]=='run':run()
