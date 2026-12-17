from trials import *
from statistics import median
def batches(p):
 slots={}
 for r in rows(p):
    if int(r['round'])<0:continue
    k=tuple(r[x] for x in ('round','block','kind','leg'))
    v=(r['label'],int(r['batch']))
    assert slots.setdefault(k,v)==v
 pairs=defaultdict(lambda:defaultdict(list))
 for (*k,j),(label,value) in slots.items():
    pairs[tuple(k)][label].append(value)
 return {k:(sum(x['A'])/2e6,sum(x['B'])/2e6) for k,x in pairs.items() if len(x['A'])==len(x['B'])==2}
def controls(path):
 z=batches(path)
 aa=[100*(b/a-1) for (r,i,k),(a,b) in z.items() if k=='AA']
 legs=[a for (r,i,k),(a,b) in z.items() if k=='AA']
 dose=[100*(b/a-1) for (r,i,k),(a,b) in z.items() if k=='dose']
 ok=median(list(map(abs,aa)))<=5 and abs(median(aa))<=2 and median(legs)>=20
 if 'cal' in path.name:
    ok=ok and len(aa)==len(dose)==12 and sum(x>0 for x in dose)>=10 and 2<=median(dose)<=8
 else:ok=ok and len(aa)==32 and len(z)==96
 return dict(leg=median(legs),signed=median(aa),noise=median(list(map(abs,aa))),worst=max(map(abs,aa)),dose=median(dose) if dose else None,positive=sum(x>0 for x in dose),qualified=ok)
if __name__=='__main__':
 for path in sorted(raw.glob('cal?.csv')):print(path,controls(path))
