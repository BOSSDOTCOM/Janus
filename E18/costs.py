"""Deterministic post-training decomposition. Rank and conditioning of raw signed adjustable columns."""
from train import *
from fractions import Fraction
def condition(v):
 cols=list(zip(*[x[1:17] for x,y in v]))
 G=[[dot(a,b) for b in cols] for a in cols]
 n=len(cols);p=0
 z=[[Fraction(x) for x in row]+[Fraction(i==j) for j in range(n)] for i,row in enumerate(G)]
 norm=lambda m:max(sum(abs(x) for x in row) for row in m)
 for j in range(n):
    t=next((i for i in range(p,n) if z[i][j]),None)
    if t==None:continue
    z[t],z[p]=z[p],z[t]
    z[p]=[x/z[p][j] for x in z[p]]
    for i in range(n):
        if i!=p and z[i][j]:z[i]=[x-z[i][j]*y for x,y in zip(z[i],z[p])]
    p+=1
 return dict(rank=p,kappaInf=float(norm(G)*norm([r[n:] for r in z])) if p==n else None,density=[sum(t!=0 for t in c) for c in cols])
def bill(rows,f,events0):
 labels=[r for r in rows if r.get('ok')]
 ok=[r for r in rows if r['r']['reason']=='ok']
 x=[(t['r']['B'],t['target']) for t in labels]
 w=f['w'];n=len(x);err=[dot(w,u)-y for u,y in x]
 assert n==f['retained']
 counts=Counter(t['r']['reason'] for t in rows)
 e=[t for t in events0 if t['t']<=f['t']]
 def total(k):return sum(sum(y['ms'] for y in z[k]) for z in ok)
 def raw(z):return gap(z['hi'] or z['lo'])
 final=sum(q['price'] for q in e if q['event']=='answer')
 return dict(n=n,inspected=len(rows),availability=counts,lo=sum(bool(z['lo']) for z in ok),hi=sum(bool(z['hi']) for z in ok),teacherMs=final,innerLow=total('lo'),innerHigh=total('hi'),screenMs=sum(z['r']['ms'] for z in rows),
     fitMs=sum(z['t']-z['at'] for z in e if z['event']=='fit'),receipt=f['t'],margin=f['deadline']-f['t'],terms=w,
     clipped=sum(abs(raw(z))>125 for z in labels),threshold=sum(abs(raw(z))<12 for z in ok),
     bound=[i for i,r in enumerate(radius) if r and abs(prior[i]-w[i])==2*r],drift=sum(abs(x-y) for x,y in zip(w,prior)),
     rmse=math.sqrt(st.mean(v*v for v in err)),mae=st.mean(map(abs,err)),pressure=500/n,
     families=len({tuple(t['r']['path'][:2]) for t in labels}),patterns=len({tuple(t[0]) for t in x}),**condition(x))
def summary():
 s=rd('selection.json');costs={};selection={};shared={}
 for a in s['fits']:
    group=['Stable','Shallow']+(['Deep'] if a in s['long'] else [])
    costs[a]={};shared[a]={};ids={}
    for k in group:
        rows,fits=records(a,k)
        ev=events('core',a,k)
        if len(fits)>3:ev+=events('long',a,k)
        for f in fits:
            z=rows[:f['n']];d=str(f['deadline']//1000)
            costs[a][k+d]=bill(z,f,ev)
            h={r['r']['game'] for r in z if r.get('ok')}
            ids[k+d]=h
            if k!='Stable':
                both=len(h&ids['Stable'+d])
                shared[a][k+d]=[min(len(z),costs[a]['Stable'+d]['inspected']),both,len(h|ids['Stable'+d])]
        if k=='Stable':
            def why(t):
                l,h=t['lo'],t['hi']
                if mate(l) or mate(h):return 'mate'
                if abs(gap(h))<12:return 'small'
                return 'agree' if gap(l)*gap(h)>0 else 'conflict'
            cells=defaultdict(list)
            for t in rows:
                if t['hi']:cells[why(t)].append(t)
            selection[a]={x:dict(n=len(v),absHigh=st.mean(abs(gap(t['hi'])) for t in v),absLow=st.mean(abs(gap(t['lo'])) for t in v),
                severe=sum(abs(gap(t['hi']))>=100 for t in v),disputed=sum(gap(t['lo'])*gap(t['hi'])<0 for t in v),
                ply=st.mean(len(t['r']['path']) for t in v),hgap=st.mean(t['r']['gap'] for t in v)) for x,v in cells.items()}
    print(a,flush=True)
 write18('results/costs.json',costs);write18('results/overlap.json',shared);write18('results/admissions.json',selection)
if __name__=='__main__':summary()
