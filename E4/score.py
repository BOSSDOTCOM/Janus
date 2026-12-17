"""Read sealed observations and compute descriptive statistics. Native timings never rerun."""
from predict import *
from collections import Counter
from statistics import median as med
def write(file,rows):
    with open(file,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def pct(v):
    v=sorted(v)
    return [round(v[int(p*(len(v)-1))],4) for p in [.025,.5,.975]]
A=read('test')
B=read('dev')
P={int(i):r for i,r in json.load(open('forecast.json')).items()}
assert set(P)==set(A)
Q={i:{m:med(v) for m,v in row.items()} for i,row in A.items()}
cost=lambda method:sum(r[method] for r in Q.values())
fixed=min(conv,key=cost)
allbest=min(M,key=cost)
oracle={i:min(M,key=r.get) for i,r in Q.items()}
floor=sum(Q[i][m] for i,m in oracle.items())
for phase,records in [('dev',B),('test',A)]:
    aa=sorted(abs(x/y-1) for r in records.values() for x,y in zip(r['duplicate'],r['arithmetic']))
    print('AA',phase,med(aa),aa[int(.95*len(aa))],max(aa))
stats=[]
for name,v in calibrate().items():
    stats.append(dict(method=name,ns=med(v),min=min(v),max=max(v)))
write('probes.csv',stats)
print('fixed',fixed,allbest,'oracle',floor,1-floor/cost(fixed),Counter(oracle.values()))
print('base totals in ms',[(m,round(cost(m)/1e6,3)) for m in M])
print('margin',Counter((r['first'],r['primary']) for r in P.values()))
print('AA-like dispatch diff ns/call',pct([Q[i]['selector']-Q[i][r['primary']] for i,r in P.items()]))
def fixedmap(m):return {i:m for i in A}
def forecast(field):return {i:r[field] for i,r in P.items()}
choices={'timed':'selector','direct':'arithmetic','hindsight-fixed':fixed,'best-all-fixed':allbest}
choices={k:fixedmap(v) for k,v in choices.items()}
for f in ('primary','first','fixed','width','analytic','hand','random'):choices[f]=forecast(f)
choices['oracle']=oracle
setup=Counter()
for phase in ['short','long']:
    records=read(phase)
    raw=list(csv.DictReader(open(phase+'.csv')))
    for policy,s in [('all',M),('manual',manual),('generated',generated),('random',None)]:
        if phase=='long' and policy!='all':continue
        field=phase+'-'+policy
        options={i:s or P[i]['draw'] for i in A}
        choices[field]={i:min(options[i],key=lambda m:med(records[i][m])) for i in A}
        setup[field]=sum(int(r['ns']) for r in raw if r['method'] in options[int(r['id'])])
# Offline selection itself, including Python bookkeeping, one pass on in-memory pilot arrays.
def formation():
    x={}
    for field in setup:
        start=time.perf_counter_ns()
        phase,policy=field.split('-')
        r=pilots[phase]
        options={'all':M,'manual':manual,'generated':generated,'random':None}[policy]
        choice={i:min(options or P[i]['draw'],key=lambda m:med(r[i][m])) for i in A}
        x[field]=time.perf_counter_ns()-start
        assert choices[field]==choice
    return x
pilots={p:read(p) for p in ('short','long')}
timing=[formation() for _ in range(31)]
for f in setup:setup[f]+=med([r[f] for r in timing])
summ=[]
def regret(i,m):return Q[i][m]/Q[i][oracle[i]]-1
for key,mapping in choices.items():
    values=[regret(i,m) for i,m in mapping.items()]
    total=sum(Q[i][m] for i,m in mapping.items())
    saved=cost(fixed)-total
    summ.append(dict(policy=key,matched=sum(v<=.10000000001 for v in values),total_ns=total,saving=saved/cost(fixed),
                 median_regret=med(values),worst=max(values),setup_tuning_ns=setup[key],repay=setup[key]/saved if setup[key] and saved>0 else ''))
    print(key,summ[-1]['matched'],round(total/1e6,3),round(100*saved/cost(fixed),2),round(100*max(values),2),setup[key],summ[-1]['repay'])
write('policies.csv',summ)
rows=[];times=[]
for i,k,mode,mix,q in grid():
    row=(B|A)[i]
    for m,v in row.items():
        times.append(dict(id=i,k=k,mode=mode,mix=mix,method=m,median_call_ns=med(v),ns_edge=med(v)/32768,min_ns=min(v),max_ns=max(v)))
    if i not in A:continue
    r=P[i]; best=oracle[i]
    out=dict(id=i,k=k,mode=mode,mix=mix,best=best,choice=r['primary'],best_ns=Q[i][best],selected_ns=Q[i]['selector'],
             fixed_ns=Q[i][fixed],regret=regret(i,'selector'),gap=r['gap'],fallback=r['chosen_by_fallback'])
    for field,mapping in choices.items():out[field]=mapping[i]
    rows.append(out)
write('workloads.csv',rows)
write('medians.csv',times)
for scope in ('k','mode','mix'):
    for item in sorted({p[scope] for p in P.values()}):
        ids=[i for i,r in P.items() if r[scope]==item]
        g=lambda m:sum(Q[i][m] for i in ids)
        print(scope,item,Counter(oracle[i] for i in ids),min(conv,key=g),round(100*(1-g('selector')/g(fixed)),2),
              sum(regret(i,'selector')<=.10 for i in ids))
for label,models in [('development','score'),('cal','est')]:
    c=Counter()
    for i,r in P.items():
        for m,v in r[models].items():
            if m=='arithmetic':continue
            decision=v<r[models]['arithmetic']
            ratio=Q[i][m]/Q[i]['arithmetic']
            c['count']+=1;c['correct']+=decision==(ratio<1)
            if abs(ratio-1)>.05:c[decision,ratio<1]+=1
    print(label,c)
for m in M:
    print('vs arithmetic',m,sum(r[m]<.95*r['arithmetic'] for r in Q.values()),sum(r[m]>1.05*r['arithmetic'] for r in Q.values()))
for lhs,rhs in [('word','increment'),('masked','exact'),('shuffle','vector'),('compact','dense'),('hybrid','increment')]:
    print('pair',lhs,rhs,[(k,round(med([r[lhs]/r[rhs] for i,r in Q.items() if P[i]['k']==k]),3)) for k in (1,4,16)])
rng=random.Random(27432)
bs=[]
for b in range(3000):
    totals=Counter()
    for i,r in A.items():
        draws=rng.choices(range(13),k=13)
        for m in conv+['selector']:
            v=r[m]
            totals[m]+=med([v[d] for d in draws])
    bs.append(1-totals['selector']/min(totals[m] for m in conv))
print('95% paired',pct(bs))
print('Worst 4',[(r['id'],r['best'],r['choice'],r['regret']) for r in sorted(rows,key=lambda r:-r['regret'])[:4]])
print('top 3',[(r['id'],r['best'],r['choice'],r['regret']) for r in sorted(rows,key=lambda r:r['regret'])[:3]])
print('Raw call costs including all warmups and alternatives',[(p,sum(int(r['ns']) for r in csv.DictReader(open(p+'.csv')))) for p in ('cal','dev','short','long','test')])
