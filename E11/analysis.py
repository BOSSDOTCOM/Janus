from run import *
import statistics as st,random,math
from collections import defaultdict,Counter
folder=Path('analysis')
def save(name,rr):
 folder.mkdir(exist_ok=True)
 with open(folder/(name+'.csv'),'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rr[0]);w.writeheader();w.writerows(rr)
def pct(x,y):return 100*(1-y/x)
def ci(a,b):
 r=random.Random(1109);n=len(a);s=[]
 for _ in range(5000):
  ix=r.choices(range(n),k=n)
  s.append(pct(sum(a[i] for i in ix),sum(b[i] for i in ix)))
 s.sort();return s[125],s[4874]
def summary(a,b):
 n=len(a);x=sum(a);y=sum(b)
 diff=[v-u for u,v in zip(a,b)]
 loo=[pct(x-u,y-v) for u,v in zip(a,b)]
 low,high=ci(a,b)
 return dict(N=n,base=x,other=y,saved=pct(x,y),lo=low,hi=high,mean0=x/n,mean1=y/n,med0=st.median(a),med1=st.median(b),
  p950=sorted(a)[math.ceil(n*.95)-1],p951=sorted(b)[math.ceil(n*.95)-1],wins=sum(v<0 for v in diff),losses=sum(v>0 for v in diff),
  maxLoss=max(diff),maxGain=-min(diff),looMin=min(loo),looMax=max(loo))
def groups(f,keys):
 d=defaultdict(list)
 for r in data(f):d[tuple(r[k] for k in keys.split())].append(r)
 return d
def structure():
 work=[];eff=[];individual=[]
 for a in ('test','replica'):
  for name in ('4','5','6','7','cap','alt','ray'):
   stem=a+name;f=Path('raw',stem+'.csv')
   g=groups(f,'game')
   for z in g.values():
    assert len({r['value'] for r in z})==1
    for ids in ([1,2,3,4,5,6,7,8,9,10,11,12,13,14,16,17,90,91,92,93],[15,18,19]):
     sub=[r for r in z if int(r['m']) in ids and r['slots']=='1024']
     assert len({(r['n'],r['pv']) for r in sub})<=1,(stem,z[0]['game'])
     assert len({r['hash'] for r in sub if int(r['m'])<90})<=1
   for (m,n),z in groups(f,'m slots').items():
    assert len(z)==len(g)
    sm={k:sum(int(x[k]) for x in z) for k in 'n replay steps cert packed overflow history hit'.split()}
    work.append(dict(sample=stem,m=m,slots=n,bytes=charge(int(m),int(n)),games=len(g),**sm))
   if name!='cap':
    ref=[x for x in data(f) if x['m']=='1'] or [x for x in data(f) if x['m']=='91']
    for m in ('15','20','21'):
     alt=[x for x in data(f) if x['m']==m]
     if not alt:continue
     assert [x['game'] for x in ref]==[x['game'] for x in alt]
     eff.append(dict(sample=stem,m=m,**summary(*[[int(x['n']) for x in rs] for rs in [ref,alt]])))
     for x,y in zip(ref,alt):
      individual.append(dict(sample=stem,m=m,game=x['game'],base=x['n'],other=y['n'],delta=int(y['n'])-int(x['n'])))
 save('work',work);save('visits',eff);save('individual',individual)
def control(f):
 leg=defaultdict(dict);aa=[];dose=[];ms=[]
 for r in data(f):
  if r['kind'] in ['AA','dose']:
   leg[r['block'],r['kind']][r['leg']]=(r['label'],int(r['batch']))
 for (_,k),z in leg.items():
  assert len(z)==4
  a,b=[sum(t for s,t in z.values() if s==l) for l in 'AB']
  (aa if k=='AA' else dose).append(100*(b/a-1))
  if k=='AA':ms.extend(t/1e6 for s,t in z.values())
 md=st.median;sign=md(aa);noise=md(map(abs,aa))
 ok=abs(sign)<=2 and noise<=5 and md(ms)>=20
 if dose:ok=ok and len(aa)==len(dose)==8 and 5<=md(dose)<=15 and sum(i>0 for i in dose)>=7
 else:ok=ok and len(aa)==16
 return dict(file=f.stem,legs=md(ms),signed=sign,noise=noise,max=max(map(abs,aa)),dose=md(dose) if dose else '',positive=sum(i>0 for i in dose),ok=ok)
def clocks():
 ctl=[control(f) for f in sorted(Path('dev').glob('cal*.csv'))+sorted(Path('raw').glob('sensitivity*.csv'))]
 games=[];main=[];grid=[]
 for arm in ('test','replica'):
  for i in range(2):
   for name,(x,y) in pairs.items():
    stem=arm+name+str(i);f=Path('raw',stem+'.csv');ctl.append(control(f))
    by=defaultdict(Counter);blocks={}
    for r in data(f):
     if r['kind']!='AB':continue
     m=int(r['m']);assert m==(x if r['label']=='A' else y)
     by[r['game']][m]+=int(r['ns'])
     blocks[int(r['round']),int(r['block']),int(r['leg']),m]=int(r['batch'])
    assert len(by)==48 and len(blocks)==128
    def sums(m,r=None):
     return [sum(v for (k,j,l,w),v in blocks.items() if j==b and w==m and (r==None or r==k))/(4e6 if r==None else 2e6) for b in range(16)]
    a,b=[[by[g][m]/4e6 for g in sorted(by)] for m in [x,y]]
    for g,u,v in zip(sorted(by),a,b):games.append(dict(sample=stem,game=g,a=u,b=v,delta=v-u,pct=pct(u,v)))
    bl,bh=ci(sums(x),sums(y))
    main.append(dict(sample=stem,A=x,B=y,**summary(a,b),blockLo=bl,blockHi=bh,pass0=pct(sum(sums(x,0)),sum(sums(y,0))),pass1=pct(sum(sums(x,1)),sum(sums(y,1))),qualified=ctl[-1]['ok'] and ctl[4+i]['ok']))
   for tag in ('cap','shallow','deep','alt','ray'):
    for (m,n),z in groups(Path('raw',arm+tag+'grid'+str(i)+'.csv'),'m slots').items():
     r=[x for x in z if x['kind']=='grid']
     grid.append(dict(sample=arm+tag,layout=i,m=m,slots=n,charge=charge(int(m),int(n)),games=len(r)//2,ms=sum(int(x['ns']) for x in r)/2e6,visits=sum(int(x['n']) for x in r)//2))
 save('timing',main);save('controls',ctl);save('times',games);save('grid',grid)
 for x in main:print(x['sample'],*(round(x[k],3) for k in ['base','other','saved','lo','hi','blockLo','blockHi','looMin','looMax']),x['qualified'])
if __name__=='__main__':structure();clocks()
