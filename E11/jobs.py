from pathlib import Path
import csv,json,subprocess as sp,sys,hashlib,time,concurrent.futures as cf
assert __debug__
out=Path('../out/e11')
def data(f):return list(csv.DictReader(open(f)))
def invoke(dest,key,arm,n,d,ids,task='stat',layout=0,size=1,ev=0,seed=1190):
 exe=out/(('stat' if task=='stat' else 't'+str(layout))+'.exe')
 p=Path(dest,key+'.csv')
 p.parent.mkdir(exist_ok=True,parents=True)
 if p.exists():return
 s=time.perf_counter()
 cmd=[str(exe),task,arm,str(n),str(d),str(ev),'0',','.join(map(str,ids)),str(seed),str(size)]
 with p.with_suffix('.part').open('xb') as f:r=sp.run(cmd,check=True,stdout=f,stderr=sp.PIPE,timeout=240)
 p.with_suffix('.part').rename(p)
 print(key,round(time.perf_counter()-s,2),r.stderr.decode().strip(),flush=True)
def select():
 costs={}
 for f in sorted(Path('dev').glob('rank*.csv')):
  for r in data(f):
   if r['kind']=='grid':
    m=int(r['m'])
    costs[m]=costs.get(m,0)+int(r['ns'])
 def best(ids):return min(ids,key=lambda k:(costs[k],k))
 return dict(A=best([1,2,3,4,5,6,10,11,12,13,90,91,92,93]),B=best([7,8,9,15,18,19]),W=best([1,2,3,4,5,6,7,8,9,10,11,12,13,15,18,19,90,91,92,93]),ns=costs)
if __name__=='__main__':
 for j,a in enumerate(['devtest','devreplica']):
  for i in range(2):
   invoke('dev','rank'+str(j)+str(i),a,8,6,[90,91,92,93,*range(22)],'grid',i,4,seed=1140+i+2*j)
   invoke('dev','cal'+str(j)+str(i),a,8,5,[5,5],'cal',i,1,seed=1130+i+2*j)
 print(select())
