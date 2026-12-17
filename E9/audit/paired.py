"""Recalculate structural opportunities, alias sensitivity and risk independently."""
from review import *
from json import loads

def tail(a,b):
    losses=sorted((max(0,y-x) for x,y in zip(a,b)),reverse=True)
    q,r=divmod(len(a),20)
    return round((sum(losses[:q])*20+losses[q]*r)/len(a),4)
def paired(arm,choices):
    f=raw/(arm+'5.csv')
    ids=named[arm];rows=defaultdict(dict)
    for r in read(f):
        assert r['d']=='5' and r['eval']=='0' and r['qdepth']=='1'
        rows[int(r['method'])][r['game']]=r
    def series(m,k='n'):return [int(rows[m][g][k]) for g in ids]
    def total(m,k='n'):return sum(series(m,k))
    print(arm,'D5',len(ids),'games')
    for m in sorted(rows):
        assert set(rows[m])==set(ids)
        print(m,*[total(m,k) for k in 'n q ev scouts known stronger saved retry outerRetry rework reads compatible used'.split()])
    opp=100*total(1,'outerRetry')/total(1)
    hits=sum(z>0 for z in series(8,'used'))
    delta=pct(total(1),total(8))
    print('outer retry %',round(opp,3),'hit games',hits,'net saved',round(delta,3),'L2',opp>=5 and 4*hits>=len(ids) and delta>=3)
    print('evaluations avoided',total(1,'ev')-total(8,'ev'))
    for a,b in choices:
        x,y=series(a),series(b)
        print('visit contrast',a,b)
        contrast(ids,x,y)
        print('medians',median(x),median(y),'severe',sum(v>=2*u and v-u>=5000 for u,v in zip(x,y)),'tail',tail(x,y),'perfect within pair',min(sum(x),sum(y))-sum(map(min,x,y)))
        z=next(r for r in read(base/'analysis/cost.csv') if r['sample']==arm+'5' and int(r['x'])==a and int(r['y'])==b)
        assert sum(x)==int(z['A']) and sum(y)==int(z['B']) and abs(float(z['tail'])-tail(x,y))<.0001
    for a in (0,1):
        if a+100 in rows:
            print('plain over guard',a,pct(total(a),total(a+100)))
    for a,b in [(8,11),(8,69),(8,73),(8,9),(1,19)]:
        print('alternate',a,b,'delta n',total(b)-total(a),'pcts',round(pct(total(a),total(b)),4),'tie visits',sum(x==y for x,y in zip(series(a),series(b))))
    print('q leaf difference M1->8',total(1,'q')-total(8,'q'),'reported outer retry delta',total(1,'outerRetry')-total(8,'outerRetry'),'observable net saving',total(1)-total(8))
def partition(arm):
    z=defaultdict(Counter)
    keys='n q ev retry normal outerProbe outerRetry rework used'.split()
    for row in read(raw/(arm+'.csv')):
        z[int(row['method'])].update({k:int(row[k]) for k in keys})
    delta={k:z[1][k]-z[8][k] for k in keys}
    assert delta['n']==sum(delta[k] for k in ('normal','outerProbe','outerRetry'))
    print(arm,'M1 less M8',delta)
    print('M8,11,69 visits and compatible cuts',[(m,z[m]['n'],z[m]['used']) for m in (8,11,69)])
if __name__=='__main__':
    pick=loads((base/'nominees.json').read_text())
    for arm in ('test','replica'):
        paired(arm,[(1,8),(pick['A'],pick['B']),(0,pick['W'])])
        for t in ('4','5'):partition(arm+t)
