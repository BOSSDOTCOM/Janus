from pathlib import Path
from collections import defaultdict,Counter
import subprocess as sp,csv,sys,statistics as st,time,hashlib,json,concurrent.futures as cf
assert __debug__
out=Path('../out/e10')
A=['1:89','2:89','4:409','5:682']+[f'{m}:680' for m in range(14,22)]+['22','24']
B=['6','7','9']
def names(x):return list(dict.fromkeys(x))
def rows(f):
 with open(f) as stream:yield from csv.DictReader(stream)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(folder,name,task,arm,count,d,ids,i=0,size=1,ev=0,arch=0,seed=1010):
 p=Path(folder,name+'.csv');p.parent.mkdir(exist_ok=True)
 if p.exists():return
 exe=out/(('lab' if task=='stat' else 't'+str(i))+'.exe')
 if task!='stat':assert digest(exe)==json.load(open('build.json'))['t'+str(i)][2]
 cmd=[str(exe),task,arm,str(count),str(d),str(ev),str(arch),','.join(ids),str(seed+i),str(size)]
 start=time.perf_counter()
 with p.with_suffix('.part').open('xb') as f:
  t=sp.run(cmd,stdout=f,stderr=sp.PIPE,timeout=360,check=True)
 p.with_suffix('.part').rename(p)
 print(name,round(time.perf_counter()-start,3),t.stderr.decode().strip(),flush=True)
def dev():
 for i in [0,1]:
  run('dev','cal'+str(i),'cal','oldreplica',24,5,['6','6'],i,2,seed=300)
  run('dev','screen'+str(i),'grid','oldtest',32,5,['99']+A+B,i,4,seed=310)
def idof(r):return r['m']+(':'+r['slots'] if r['slots']!='1024' else '')
def pick():
 totals=Counter()
 for i in [0,1]:
  for r in rows('dev/screen%d.csv'%i):
   if r['kind']=='grid':totals[idof(r)]+=int(r['ns'])
 assert set(totals)==set(['99']+A+B)
 choose=lambda ids:min(ids,key=lambda k:(totals[k],int(k.split(':')[0])))
 a,b=choose(A),choose(B)
 w=choose([a,b])
 return dict(A=a,B=b,W=w,C=w if ':' not in w else '6',ms={k:v/4e6 for k,v in totals.items()})
def controls(f):
 legs=defaultdict(dict)
 for r in rows(f):
  if r['kind'] in ['AA','dose']:legs[r['block'],r['kind']][r['leg']]=(r['label'],int(r['batch']))
 aa=[];dose=[];duration=[]
 for (block,k),t in legs.items():
  a,b=[sum(v for name,v in t.values() if name==z)/2e6 for z in 'AB']
  if k=='AA':aa.append(100*(b-a)/a);duration.extend([a,b])
  else:dose.append(100*(b-a)/a)
 med=st.median
 gate=med(list(map(abs,aa)))<=5 and abs(med(aa))<=2 and med(duration)>=20
 if 'cal' in str(f):gate=gate and len(aa)==len(dose)==12 and sum(v>0 for v in dose)>=10 and 2<=med(dose)<=8
 else:gate=gate and len(aa)==16
 return dict(name=f.stem,ms=med(duration),signed=med(aa),noise=med(list(map(abs,aa))),worst=max(map(abs,aa)),dose=med(dose) if dose else '',slower=sum(v>0 for v in dose),ok=gate)
if __name__=='__main__':
 dev()
 for i in [0,1]:print(controls(Path('dev/cal%d.csv'%i)))
 print(pick())
 Path('choice.json').write_text(json.dumps(pick(),indent=1))
