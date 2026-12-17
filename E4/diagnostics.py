"""Descriptive after-lock analyses, no prediction revision or new kernel timings."""
from predict import *
from collections import Counter
from statistics import median as med
A=read('test')
P={int(i):r for i,r in json.load(open('forecast.json')).items()}
C=list(csv.DictReader(open('workloads.csv')))
D={i:{m:med(v) for m,v in r.items()} for i,r in A.items()}
total=lambda m:sum(r[m] for r in D.values())
fixed=min(conv,key=total)
keep=lambda i: min(M,key=D[i].get)
print('Primary',fixed,'selector',total('selector'),'fixed',total(fixed))
for family in [M,conv]:
    baseline=min(family,key=total)
    for k in [1,4,16]:
        ids=[i for i,p in P.items() if p['k']==k]
        rank=lambda m:sum(D[i][m] for i in ids)
        print('K fixed',k,baseline,min(family,key=rank),rank(min(family,key=rank)),rank('selector'))
for label,key in [('dev','score'),('cal','est')]:
    for threshold in [0,.05]:
        tp=tn=fp=fn=0
        for i,r in P.items():
            for m,v in r[key].items():
                if m=='arithmetic':continue
                y=D[i][m]/D[i]['arithmetic']
                if abs(y-1)<=threshold:continue
                d=v<r[key]['arithmetic']
                tp+=d and y<1;fp+=d and y>=1
                tn+=not d and y>=1;fn+=not d and y<1
        print(label,threshold,tp,tn,fp,fn,'always-faster',round((tp+fn)/(tp+tn+fp+fn),4))
for scope in ('mode','mix','k'):
    for x in sorted({r[scope] for r in P.values()}):
        ids=[i for i,p in P.items() if p[scope]==x]
        agg=lambda m:sum(D[i][m] for i in ids)
        print('profile',x,*[round(agg(m)/len(ids)/32768,3) for m in ('arithmetic','word','increment','conservative','selector')],round(sum(D[i][keep(i)] for i in ids)/len(ids)/32768,3))
for fallback in [True,False]:
    ids=[i for i,p in P.items() if p['chosen_by_fallback']==fallback]
    print('fallback',fallback,len(ids),sum(D[i]['selector']>1.1*D[i][keep(i)] for i in ids))
for m in ['word','increment','exact','conservative','masked','predict','group2','shuffle']:
    ratios=[D[i][m]/D[i]['word'] for i in A]
    print('versus word',m,'wins',sum(v<.95 for v in ratios),'losses',sum(v>1.05 for v in ratios))
gen=['group2','group3','shuffle','polynomial']
print('Generated vs best conventional by matched workload')
for i in sorted(A):
    g,b=[min(m,key=D[i].get) for m in [gen,conv]]
    if D[i][g]<.95*D[i][b]:
        print(i,g,b,round(1-D[i][g]/D[i][b],5),sum(a<b for a,b in zip(A[i][g],A[i][b])))
for phase in ('short','long'):
    rows=list(csv.DictReader(open(phase+'.csv')))
    for i,r in read(phase).items():
        assert len({z['sum'] for z in rows if int(z['id'])==i})==1
        assert len(r)==15 and all(len(t)==3 for t in r.values())
        assert min(M,key=lambda m:med(r[m]))==next(q for q in C if int(q['id'])==i)[phase+'-all']
print('Both tuner checksum and selection checks PASS')
for i in [38,20,7,39]:
    p=P[i]
    print('case',i,p['first'],p['primary'],keep(i),'estimates',[(m,p['score'][m],D[i][m]) for m in dict.fromkeys([p['first'],p['primary'],keep(i)])])
for x in ['test','short','long','dev']:
    rows=list(csv.DictReader(open(x+'.csv')))
    print(x,'total ns',sum(int(a['ns']) for a in rows),'excluding duplicate',sum(int(a['ns']) for a in rows if a['method']!='duplicate'))
# Selection overhead sensitivity. Same 36 pre-shipped methods, fixed cost vs repeated use.
tune=next(r for r in csv.DictReader(open('policies.csv')) if r['policy']=='short-all')
d=total('selector')-sum(D[i][r['primary']] for i,r in P.items())
for price in [0,d,36*1800]:
    t=int(tune['total_ns'])+price
    print('dispatch sensitivity',price,'tune ns',t,'repay vs fixed',float(tune['setup_tuning_ns'])/(total(fixed)-t),'vs already fitted',float(tune['setup_tuning_ns'])/(total('selector')-t))
