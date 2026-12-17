from pathlib import Path
import hashlib, csv
def rows(x):
 return list(csv.DictReader(open('../E10/raw/'+x+'.csv')))
for name in ('archive','supplement','freeze'):
 for l in Path('../E10/'+name+'.sha256').read_text().splitlines():
  h,p=l.split(' ',1)
  assert hashlib.sha256(Path('../E10',p).read_bytes()).hexdigest()==h
print('D arm n visits used cross share per1000')
for d in '456':
 pool=[]
 for a in ['test','replica']:
  def get(depth,m):
   r=[x for x in rows(a+depth) if x['m']==m]
   assert len(set(x['game'] for x in r))==len(r)
   return {x['game']:x for x in r}
  ids=list(get('6','24'))
  assert len(ids)==32
  t=get(d,'24');r=get(d,'1')
  assert ids==list(t)[:32]
  for i in ids:
   for k in 'value n pv used cross stores'.split(): assert t[i][k]==r[i][k]
  group=[t[i] for i in ids]
  assert not set(ids)&{v['game'] for v in pool}
  pool+=group
  def emit(a,z):
   n,u,c=[sum(int(x[k]) for x in z) for k in ['n','used','cross']]
   print(d,a,len(z),n,u,c,round(100*c/u,4),round(1000*c/n,4))
  emit(a,group)
 emit('both',pool)
for a in ['test','replica']:
 for m in ['1','24']:
  z=[x for i in '01' for x in rows(a+'depth'+i) if x['kind']=='grid' and x['m']==m]
  assert len(z)==32
  print(a,m,sum(int(x['ns']) for x in z)/4e6)
