"""Second analysis, no import from the trial runner or primary estimators."""
from pathlib import Path
import csv,random,statistics as st,json
from collections import Counter,defaultdict
def records(f):return list(csv.DictReader(open(f)))
def effect(a,b):return 100*(sum(a)-sum(b))/sum(a)
def check(x,z):assert abs(x-float(z))<1e-7,(x,z)
def bounds(x,y):
 # Recreate Random.choices with replacement using uniform order statistics.
 r=random.Random(1109);n=len(x);d=[]
 for k in range(5000):
  js=[int(r.random()*n) for _ in x]
  s=sum(x[i] for i in js);t=sum(y[i] for i in js);d.append(100*(s-t)/s)
 d.sort()
 return d[125],d[-126]
raw=Path('raw')
checks=0;timed=0
for a in ['test','replica']:
 game=[t.split('|')[1] for t in Path('data',a+'.txt').read_text().splitlines()]
 bad=set()
 known=[s.split('histories ')[-1] for s in Path('data/overlap.log').read_text().splitlines() if s.startswith('root IDs')]
 bad.update(known[int(a=='replica')].split(','))
 players=json.load(open('data/'+a+'.json'))['participants']
 freq=Counter(i for row in players.values() for i in row)
 bad.update(k for k,v in players.items() if max(freq[i] for i in v)>1)
 groups={line.split('|')[1]:' '.join(line.split('|')[3].split()[:2]) for line in Path('data',a+'.txt').read_text().splitlines()}
 z=records(raw/(a+'6.csv'));out={(x['game'],x['m']):(int(x['value']),int(x['n']),int(x['key'])) for x in z}
 assert len(out)==48*19
 for i in [0,1]:
  for label,x,y in [('screen','92','15'),('proof','18','15'),('direct','90','91'),('engine','91','15')]:
   name=a+label+str(i)
   trial=records(raw/(name+'.csv'));timed+=len(trial)
   block={};cost=defaultdict(lambda:[0,0]);seq=defaultdict(dict)
   for t in trial:
    g=t['game'];m=t['m']
    assert out[g,m]==(int(t['value']),int(t['n']),int(t['key']))
    if t['kind']=='warm':continue
    j,k,l=[int(t[u]) for u in ('round','block','leg')]
    key=t['kind'],j,k
    seq[key][l]=t['label']
    ident=key,l
    b,h=block.setdefault(ident,(int(t['batch']),set()))
    assert b==int(t['batch']) and g not in h
    h.add(g)
    if t['kind']=='AA':assert m==x
    else:
     assert m==(x if t['label']=='A' else y)
     cost[g][int(m==y)]+=int(t['ns'])
   assert len(seq)==48 and len(block)==192 and len(cost)==48
   assert all(len(g)==3 for n,g in block.values())
   assert all(''.join(p[l] for l in range(4)) in ('ABBA','BAAB') for p in seq.values())
   for tag,r in [('AA',0),('AB',0),('AB',1)]:
    assert sum(seq[tag,r,k][0]=='A' for k in range(16))==8
   A,B=zip(*(cost[g] for g in sorted(cost)))
   row,=[t for t in records('analysis/timing.csv') if t['sample']==name]
   check(sum(A)/4000000,row['base']);check(sum(B)/4000000,row['other']);check(effect(A,B),row['saved'])
   u,v=bounds(A,B);check(u,row['lo']);check(v,row['hi'])
   def pair(tag,k):
    vals=[0,0]
    for j in range(1+(tag=='AB')):
     for l,h in seq[tag,j,k].items():
      vals[int(h=='B')]+=block[(tag,j,k),l][0]
    return vals
   u,v=bounds(*zip(*(pair('AB',k) for k in range(16))))
   check(u,row['blockLo']);check(v,row['blockHi'])
   delta=[100*(b-a)/a for a,b in [pair('AA',k) for k in range(16)]]
   rc,=[t for t in records('analysis/controls.csv') if t['file']==name]
   check(st.median(delta),rc['signed']);check(st.median(map(abs,delta)),rc['noise'])
   def drop(D):
    return effect(*zip(*(cost[g] for g in cost if g not in D)))
   rem=[drop({g for g in cost if groups[g]==h}) for h in set(groups.values())]
   print(name,'observed,exclude flags,opening omission range',*[round(w,4) for w in [effect(A,B),drop(bad),min(rem),max(rem)]])
   checks+=1
 for f in sorted(raw.glob(a+'*grid?.csv')):
  tag=f.stem[len(a):-5]
  structural=records(raw/(a+dict(cap='cap',deep='7',shallow='5',alt='alt',ray='ray')[tag]+'.csv'))
  lookup={(t['game'],t['m'],t['slots']):tuple(int(t[i]) for i in ('value','n','key')) for t in structural}
  for t in records(f):
   assert lookup[t['game'],t['m'],t['slots']]==tuple(int(t[i]) for i in ('value','n','key'))
   timed+=1
print('PASS',checks,'registered cells,',timed,'fresh timing rows including warmup')
