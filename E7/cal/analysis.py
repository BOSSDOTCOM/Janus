import csv,itertools,math
from pathlib import Path
from statistics import median
from collections import defaultdict
def require(ok,*details):
    if not ok: raise ValueError(details)
def quant(a,q):
    x=(len(a)-1)*q;i=int(x);v=sorted(a)
    return v[i]+(x-i)*(v[min(i+1,len(a)-1)]-v[i])
def mde(v):
    x=[math.log(1+r/100) for r in v];m=median(x)
    for i in range(301):
        p=sum(y-m+math.log1p(i/1000)>0 for y in x)/len(x)
        if sum(math.comb(24,k)*p**k*(1-p)**(24-k) for k in range(18,25))>=.8:return i/10
    return None
def analysis(dest):
    dest.mkdir(exist_ok=True)
    groups=defaultdict(list);legs=[];rows=[]
    for layout,period in itertools.product(range(2),range(3)):
        with open(f'period{period}_layout{layout}.csv') as f:
            samples=[{k:int(v) for k,v in row.items()} for row in csv.DictReader(f)]
        require(len(samples)==390,'trace length')
        require(all(a['start']+a['ticks']<=b['start'] for a,b in zip(samples,samples[1:])),'chronology')
        require([s['block'] for s in samples[:6]]==[-3,-2,-1]*2,'warmups')
        for j in range(6,390,4):
            part=samples[j:j+4];x=part[0];p,d,b=x['profile'],x['dose'],x['block']
            require(all((r['period'],r['layout'],r['profile'],r['dose'],r['leg'],r['seq'],r['block'])==(period,layout,p,d,i,((j-6)//4)%12,(j-6)//48) for i,r in enumerate(part)),'quad')
            order=''.join('AB'[r['b']] for r in part)
            require(order in ['ABBA','BAAB'],'order')
            ref=next(r['sweeps'] for r in part if not r['b'])
            require(all(r['sweeps']==ref+r['b']*max(0,d)*ref//100 and r['fn']==(r['b'] and d==-1) for r in part),'work')
            def effect(rs):
                a=sum(r['ticks'] for r in rs if not r['b'])
                k=sum(r['ticks'] for r in rs if r['b'])
                return 100*(k/a-1)
            v=effect(part);pairs=[effect(part[:2]),effect(part[2:])]
            if order=='BAAB':pairs.reverse()
            groups[layout,p,d].append((period,v,pairs[0],pairs[1],order))
            legs.extend(part)
            rows.append([layout,p,d,period,b,x['seq'],order,v,*pairs])
    with open(dest/'observations.csv','w',newline='') as f:
        csv.writer(f).writerows([['layout','profile','dose','period','block','slot','order','mirrored_pct','ab_pct','ba_pct'],*rows])
    report=[];grid={d:True for d in (1,3,5,10)}
    for key in sorted(groups):
        l,p,d=key;g=groups[key]
        require(len(g)==24 and all(sum(t==period and o=='ABBA' for t,v,a,b,o in g)==4 for period in range(3)),'balance')
        values=sorted(x[1] for x in g);aa=list(map(abs,values));single=[abs(y) for x in g for y in x[2:4]]
        def stats(i,absval=False):return median(abs(x[i]) if absval else x[i] for x in g)
        if d>0:grid[d]&=values[6]>0
        report.append([l,p,d,median(values),values[6],values[17],median(aa),quant(aa,.9),max(aa),median(single),stats(2),stats(3),mde(values) if d==0 else '',*[median(abs(x[1]) for x in g if x[0]==period) for period in range(3)],*[median(x[1] for x in g if x[4]==o) for o in ['ABBA','BAAB']],sum(x>0 for x in values)])
    require(len(report)==24,'cell count')
    labels='layout profile dose median_pct lo hi absmedian p90abs maxabs simple_absmedian abmedian bamedian mde80 period0abs period1abs period2abs abba baab positive'.split()
    with open(dest/'summary.csv','w',newline='') as f:
        csv.writer(f).writerows([labels,*report])
    print(*labels)
    for row in report: print(*(round(x,3) if isinstance(x,float) else x for x in row))
    print('Qualification',all(row[6]<=5 for row in report if row[2]==0),'grid detection',grid)
    print('All levels at least',next((d for d in grid if all(grid[k] for k in grid if k>=d)),None))
    print('measured legs',len(legs),'CPU seconds',sum(r['cpu100'] for r in legs)*1e-7,'wall seconds',sum(r['ticks']/r['hz'] for r in legs))
    for p in range(2):
        durations=[1000*r['ticks']/r['hz'] for r in legs if r['profile']==p and r['b']==0]
        print('profile',p,'reference ms',min(durations),median(durations),max(durations))
if __name__=='__main__':analysis(Path('derived'))
