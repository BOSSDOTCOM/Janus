from pathlib import Path
import subprocess as sp,sys,time
assert __debug__
out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
hand=list(range(18))+list(range(68,74))
fixed=hand+[18,19]+list(range(100,110))
def cell(arm,tag,d,k,ms,ev=0,q=1):
    dest=out/(tag+'.csv')
    if dest.exists():return
    t=time.perf_counter()
    with dest.with_suffix('.part').open('xb') as f:
        sp.run(['../out/e9/collect.exe',arm,str(d),str(k),str(ev),str(q),','.join(map(str,ms))],stdout=f,check=True,timeout=240)
    dest.with_suffix('.part').rename(dest)
    print(tag,round(time.perf_counter()-t,3),flush=True)
if __name__=='__main__':
 for stage in sys.argv[2:]:
    if stage=='pilot':
        cell('train','pilot',5,16,fixed)
        cell('train','deep',6,4,[0,1,2,7,8,9,10,100,101])
    if stage=='old':
        for a in ['test','replica']:cell('old'+a,'old'+a,4,192,fixed)
    if stage=='train':
        for d,k in [(4,96),(5,48)]:cell('train','train'+str(d),d,k,list(range(74)))
    if stage=='dev':cell('dev','dev',5,64,hand+[18,19]+list(range(44,68)))
