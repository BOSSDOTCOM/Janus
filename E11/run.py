from jobs import *
pairs={'engine':[91,15],'screen':[92,15],'direct':[90,91],'proof':[18,15]}
def charge(m,n):
 b=184 if m in (90,1) else 40 if m in (6,12,18,93) else 16
 t={90:56,91:56,92:240,93:240,8:168,16:72,17:104}.get(m,64)
 return 0 if not m else t+n*(b+(m==17))
def budgets():
 r=[]
 for k in (16384,32768,65536):
  for m in (1,5,6,7,15,18):
   n=(k-charge(m,0))//(charge(m,1)-charge(m,0))
   assert charge(m,n)<=k<charge(m,n+1)
   r.append(f'{m}:{n}')
 return r
allm=[90,91,92,93,*range(22)]
small=[90,91,92,2,3,4,5,6,7,8,9,10,11,12,15,18,19]
def suite(dest):
 jobs=[]
 for a in ('test','replica'):
  for name,n,d,ev,ms in [('4',16,4,0,small),('5',24,5,0,small),('6',48,6,0,[90,91,92,1,2,3,4,5,6,7,8,9,10,13,15,18,19,20,21]),('7',4,7,0,small),('cap',8,6,0,allm+budgets()),('alt',8,6,1,small),('ray',8,6,2,[1,5,6,7,15,18])]:
   jobs.append((dest,a+name,a,n,d,ms,'stat',0,1,ev))
 with cf.ThreadPoolExecutor(3) as pool:list(pool.map(lambda v:invoke(*v),jobs))
def timeall():
 for i in (0,1):
  invoke('raw','sensitivity'+str(i),'devtest',8,6,[15,15],'cal',i,1,seed=11151+i)
 for i in (0,1):
  for j,a in enumerate(('test','replica')[::1-2*i]):
   for k,(name,ms) in enumerate(list(pairs.items())[::1-2*j]):
    invoke('raw',a+name+str(i),a,48,6,ms,'main',i,3,seed=11350+100*i+10*j+k)
 for i in (1,0):
  for j,a in enumerate(('replica','test')):
   for k,(name,n,d,ev,ms) in enumerate([('cap',8,6,0,allm+budgets()),('shallow',16,5,0,small),('deep',2,7,0,[90,91,5,11,15,18,19]),('alt',8,6,1,[91,5,6,15,18]),('ray',8,6,2,[1,5,6,7,15,18])]):
    invoke('raw',a+name+'grid'+str(i),a,n,d,ms,'grid',i,2,ev,seed=11800+100*i+10*j+k)
def locked():
 for l in Path('freeze.sha256').read_text().splitlines():
  h,f=l.split(' ',1)
  assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
 assert [select()[k] for k in 'ABW']==[92,15,15]
if __name__=='__main__':
 locked()
 if sys.argv[1]=='collect':
  for k,v in json.load(open('build.json')).items():assert hashlib.sha256((out/(k+'.exe')).read_bytes()).hexdigest()==v[-1]
  suite('raw')
  timeall()
 else:suite(sys.argv[1])
