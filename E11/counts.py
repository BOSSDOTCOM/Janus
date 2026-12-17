import csv,statistics as st
from collections import Counter,defaultdict
from pathlib import Path
allrows=list(csv.DictReader(open('census.csv')))
tot=defaultdict(Counter);detail=defaultdict(Counter);games=defaultdict(Counter)
for row in allrows:
 x=Counter({k:int(v) for k,v in row.items() if k not in ('arm','game')})
 assert x['n']==sum(x[k] for k in 'empty meta same risky cross fail'.split())
 a=row['arm'];D=x['D'];w=x['w'];m=x['m'];plan=x['plan']
 if not plan:tot[D,w,m].update(x)
 if m!=24:continue
 x['try']=x['cross']+x['fail'];x['cuts']=x['cross']-x['dead']
 if x['i']<8 or plan:detail[D,plan,w].update(x)
 if not plan:
  g=games[D,a,row['game']]
  if w:g['writes']+=x['try'];continue
  g['reads']+=x['try'];g['cuts']+=x['cuts'];g['v']=x['visits']
for k,t in sorted(tot.items()):
 if k[2]!=24:continue
 print(k,' '.join(f'{s}={t[s]}' for s in 'n empty meta unused same risky cross fail moves shared two evict repeat useless dead replaced halfDiff epDiff otherDiff suffix'.split()))
 if k[1]:print('add',[t['a'+str(i)] for i in range(9)])
 else: print('j',[t['j'+str(i)] for i in range(7)])
for k,t in sorted(detail.items()):
 if k[0] in (5,6):print(k,'attempts moves prefix',t['try'],t['moves'],t['shared'])
for D in (4,5,6,7):
 r=[(g['reads']+g['writes'])*1000/g['v'] for (d,a,i),g in games.items() if d==D]
 print(D,'median range',st.median(r),min(r),max(r))
print('increased D6',sum((g['reads']+g['writes'])*games[5,a,i]['v']>(games[5,a,i]['reads']+games[5,a,i]['writes'])*g['v'] for (d,a,i),g in games.items() if d==6))
for D in (4,5,6,7):
 for a in ('test','replica'):
  for x in csv.DictReader(open('../E10/raw/'+a+str(D)+'.csv')):
   k=D,a,x['game']
   if k in games and x['m']=='24':
    assert (games[k]['v'],games[k]['cuts'])==(int(x['n']),int(x['cross']))
