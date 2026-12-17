from analysis import *
rr=[]
for a in ('test','replica'):
 for tag in ('6','7','5','4'):
  z=groups('raw/'+a+tag+'.csv','m slots')
  for m,k in sorted(z,key=lambda u:int(u[0])):
   vals=z[m,k]
   vs=sum(int(t['n']) for t in vals)
   matches=sum(int(t['hit']) for t in vals)
   if m in ('2','3','4','5','7','8','9','11','15','18','19'):
    own=[sum(int(t[q]) for t in vals) for q in ('replay','steps','cert','packed','overflow','history')]
    denom=sum(own[3:])
    rr.append(dict(sample=a+tag,m=m,perK=1000*own[0]/vs,stepsPerK=1000*own[1]/vs,hitPerK=1000*matches/vs,over=100*own[4]/denom if denom else '',risk=100*own[5]/denom if denom else ''))
save('rates',rr)
g=list(csv.DictReader(open('census.csv')))
rows=[]
for d in range(4,8):
 for arm in ['test','replica','all']:
  for group in ('all','check','sparse','ordinary'):
   z=[t for t in g if t['m']=='24' and t['plan']=='0' and int(t['D'])==d and (arm=='all' or t['arm']==arm) and (group=='all' or group==('check' if t['check']=='1' else 'sparse' if int(t['men'])<=14 else 'ordinary'))]
   if not z:continue
   def tot(k,w='01'):return sum(int(t[k]) for t in z if t['w'] in w)
   f={t['game']:int(t['visits']) for t in z};v=sum(f.values())
   def a(w):return tot('cross',w)+tot('fail',w)
   add=sum(i*tot('a'+str(i)) for i in range(10))
   rows.append(dict(D=d,arm=arm,group=group,N=len(f),v=v,read=a('0'),write=a('1'),cut=tot('cross','0')-tot('dead','0'),rate=a('01')*1000/v,moves=tot('moves'),pct=100*tot('shared')/tot('moves') if tot('moves') else 0,meanAdded=add/tot('n','1') if tot('n','1') else 0))
save('census',rows)
for r in rows:
 if r['group']=='all' and r['arm']=='all':print(r)
