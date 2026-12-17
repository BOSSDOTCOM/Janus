"""Training objectives on complete matched roots. No dev or confirmation are read."""
import csv,json,math,statistics as st
from sample import sample
from pathlib import Path
methods=[0,1,2,3,5]+list(range(13,20))+list(range(50,74))
def risk(x):
    y=sorted(x,reverse=True)
    h=len(y)*.05;i=int(h)
    return (sum(y[:i])+(h-i)*y[i])/h
def metrics(depth,n):
    tag='learn'+str(depth)
    sample('train',tag,depth,n,methods)
    raw=list(csv.DictReader(open('raw/'+tag+'.csv')))
    costs={}
    for m in methods:
        rows=[r for r in raw if int(r['method'])==m]
        visits=[int(r['n']) for r in rows]
        if m==0:base=visits
        excess=[b-a for a,b in zip(base,visits)]
        total=lambda k:sum(int(r[k]) for r in rows)
        costs[m]=dict(visits=sum(visits),clock=total('ns')/1e6,first=total('first')/total('cuts'),
             incidence=sum(x<0 for x in excess)/n,cvar=risk(excess),severe=sum(b>=2*a and b-a>=5000 for a,b in zip(base,visits)))
    return costs
a=metrics(4,256);b=metrics(5,64)
rows=[]
for m in methods:
    z=dict(mode=m)
    for d,records in [(4,a),(5,b)]:z.update({k+str(d):v for k,v in records[m].items()})
    z['loss']=sum(records[m]['visits']/records[0]['visits'] for records in (a,b))/2
    z['robust']=z['loss']+.1*sum(records[m]['cvar']*n/records[0]['visits'] for records,n in [(a,256),(b,64)])/2
    rows.append(z)
with open('raw/objectives.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
picked={}
for obj in ('visits4','clock4','first4','cvar4','loss','robust'):
    win=min([r for r in rows if r['mode']>=50],key=lambda r:-r[obj] if obj=='first4' else r[obj])
    picked[obj]=win['mode']
print(picked)
Path('nominees.json').write_text(json.dumps(picked,indent=2))
