from confirm import *
import random,math,statistics as st
assert __debug__
folder=Path('analysis')
def save(name,data):
 with open(folder/(name+'.csv'),'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
def pct(a,b):return 100*(1-b/a)
def interval(a,b):
 rng=random.Random(10193);n=len(a);q=[]
 for _ in range(5000):
  x=y=0
  for i in rng.choices(range(n),k=n):
   x+=a[i];y+=b[i]
  q.append(pct(x,y))
 q.sort();return q[125],q[4874]
def summary(a,b,ci=False):
 x,y=sum(a),sum(b);n=len(a)
 diff=[v-u for u,v in zip(a,b)]
 loo=[pct(x-u,y-v) for u,v in zip(a,b)]
 l,h=interval(a,b) if ci else ('','')
 return dict(N=n,base=x,other=y,save=pct(x,y),lo=l,hi=h,meanA=x/n,meanB=y/n,medA=st.median(a),medB=st.median(b),
  p95A=sorted(a)[math.ceil(n*.95)-1],p95B=sorted(b)[math.ceil(n*.95)-1],wins=sum(u<0 for u in diff),losses=sum(u>0 for u in diff),
  worst=max(diff),best=min(diff),looMin=min(loo),looMax=max(loo))
def size(k):
 m=int(k.split(':')[0]);n=int(k.split(':')[1]) if ':' in k else 1024
 return n*(0 if not m else 184 if m in [1,2,99] else 40 if m==4 else 24 if m==5 or 14<=m<=21 else 16)
def structural():
 totals=[];pairs0=[];oracle=[];index={}
 for f in sorted(Path('raw').glob('*.csv')):
  if next(rows(f)).get('pv') is None:continue
  g=defaultdict(dict);name=f.stem
  for r in rows(f):
   key=idof(r);game=r['game']
   assert key not in g[game]
   g[game][key]=r
  ms=list(next(iter(g.values())))
  assert all(list(t)==ms and len(set(r['value'] for r in t.values()))==1 for t in g.values())
  for t in g.values():
   for m in ['1','4','5','6','22','24']:
    if m in t and '99' in t:
     assert all(t[m][k]==t['99'][k] for k in ['n','key','pv','value'])
  index[name]=g
  for m in ms:
   c=Counter()
   for t in g.values():
    r=t[m]
    c.update({k:int(v) for k,v in r.items() if k not in 'game d ev q arch m slots value key pv ns'.split()})
   assert c['stores']==c['unused']+c['once']+c['many']
   totals.append(dict(sample=name,id=m,games=len(g),payload=size(m),**dict(c)))
  for x,y in [('0','1'),('1','2'),('1','3'),('1','8'),('1','9'),('24','7'),('99','24')]:
   if {x,y}<=set(ms):
    a,b=[[int(t[m]['n']) for t in g.values()] for m in (x,y)]
    pairs0.append(dict(sample=name,x=x,y=y,**summary(a,b,len(g)==128),severe=sum(v>=2*u and v-u>=5000 for u,v in zip(a,b))))
  for keys in [['1','2','3','8','9'],['24','7'],[str(i)+':680' for i in range(14,22)],A+B]:
   if set(keys)<=set(ms):
    base=min(sum(int(t[m]['n']) for t in g.values()) for m in keys)
    best=sum(min(int(t[m]['n']) for m in keys) for t in g.values())
    oracle.append(dict(sample=name,choices=' '.join(keys),fixed=base,oracle=best,pct=pct(base,best)))
 save('work',totals);save('visits',pairs0);save('oracle',oracle)
 return index
def physical(index):
 times=[];games=[];grids=[];aa=[controls(Path(f'dev/cal{i}.csv')) for i in range(2)]
 for f in sorted(Path('raw').glob('*.csv')):
  head=next(rows(f))
  if 'pv' in head:continue
  arm=head['arm'];tag=f.stem[len(arm):-1];mode=tag in pairs()
  ref=index[arm+({'depth':'6','alttime':'alt','raytime':'ray','cap':'grid'}.get(tag,'5'))]
  costs=defaultdict(Counter);batches={};per=Counter();nm=f.stem
  for r in rows(f):
   game=r['game'];m=idof(r);reps=int(r['reps'])
   z=ref[game][m]
   for field in ('n','value','key'):assert int(r[field])==int(z[field])*reps,(f,game,m,field)
   if r['kind'] in ['warm','AA']:continue
   i,b,l,label=[r[k] for k in ['round','block','leg','label']]
   costs[m][game]+=int(r['ns'])
   batch=int(r['batch'])
   assert batches.setdefault((i,int(b),l,m),batch)==batch
  if not mode:
   for m,g in costs.items():
    ns=sum(v for k,v in batches.items() if k[-1]==m)
    n=sum(int(ref[game][m]['n']) for game in g)
    useful=sum(int(ref[game][m]['used']) for game in g)
    drop=sum(int(ref[game]['0']['n']) for game in g)-n if '0' in next(iter(ref.values())) else 0
    grids.append(dict(sample=arm+tag,layout=f.stem[-1],id=m,payload=size(m),games=len(g),ms=ns/2e6,n=n,cut=useful,
     visitsSavedPerByte=drop/size(m) if size(m) and drop else '',cutPerKiB=useful*1024/size(m) if size(m) else '',
     nsNetPerCut=(sum(v for k,v in batches.items() if k[-1]=='0')-ns)/2/useful if useful and '0' in costs else ''))
   continue
  aa.append(controls(f));x,y=pairs()[tag]
  a,b=[[costs[m][g]/4e6 for g in ref] for m in (x,y)]
  for g,u,v in zip(ref,a,b):games.append(dict(name=nm,game=g,msA=u,msB=v))
  def blocks(m,r=None):return [sum(v for k,v in batches.items() if k[1]==j and k[3]==m and (r==None or k[0]==r))/(4e6 if r==None else 2e6) for j in range(16)]
  u,v=blocks(x),blocks(y)
  assert len(batches)==128
  l,h=interval(u,v)
  p,q=[pct(sum(blocks(x,i)),sum(blocks(y,i))) for i in ['0','1']]
  times.append(dict(name=nm,x=x,y=y,msA=sum(u),msB=sum(v),sweep=pct(sum(u),sum(v)),blockLo=l,blockHi=h,pass0=p,pass1=q,**summary(a,b,True)))
 if times:
  save('timing',times);save('games',games);save('grid',grids);save('controls',aa)
  for r in times:print(r['name'],*[round(r[k],3) for k in ['msA','msB','sweep','lo','hi','blockLo','blockHi','pass0','pass1']])
  print('qualified',sum(c['ok'] for c in aa),'of',len(aa))
if __name__=='__main__':
 folder.mkdir(exist_ok=True)
 ind=structural()
 if 'stat' not in sys.argv:physical(ind)
