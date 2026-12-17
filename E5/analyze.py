"""Post-collection analysis. Uses only raw files and fixed settings from Protocol and Lock."""
import csv,statistics,json,random
from collections import Counter,defaultdict
from pathlib import Path
from statistics import median as med
from collect import gate,choose,totals,names,tasks
from build import digest
def audit():
    for file in ['suite.freeze','policy.freeze','transfer/follow.freeze']:
        for row in Path(file).read_text().splitlines()[1:]:
            h,f=row.split()
            assert digest(Path(file).parent/f)==h,f
    assert gate()==json.load(open('gate.json'))
    assert choose(totals('dev.csv'))==list(map(int,Path('policy.txt').read_text().split()))
def save(name,rows):
    with open(name+'.csv','w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
def bounds(v):
    a=sorted(v)
    return a[int(.025*len(a))],a[int(.975*len(a))-1]
audit()
test=list(csv.DictReader(open('test.csv')))
dev=list(csv.DictReader(open('dev.csv')))
follow=list(csv.DictReader(open('transfer/timed.csv')))
charges=Counter();choice={}
for line in open('test.csv.log'):
    if line.startswith('decide '):
        _,s,g,t,m,n=line.split();charges[s,g,t]+=int(n);choice[s,g,t]=m
for r in test:
    if r['kind']=='pilot':charges[r['split'],r['stratum'],r['task']]+=int(r['ns'])
trials=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
schema={};work=Counter()
for r in dev+test+follow:
    t=r.get('task','games');s=r.get('split','follow')
    j=int(r['block'] if 'block' in r else r['trial'])
    if j<0 or r.get('kind')=='pilot':continue
    g=r.get('stratum',r.get('game'));m=r['method']
    a=trials[s,t][g][m]
    assert len(a)==j
    a.append(int(r['ns'])/int(r['reps']))
    schema[s,t,g,m]=r
for r in csv.DictReader(open('checks.csv')):
    for k in ['nodes','captures','asked','noCaptureRoots','ep','promos','castles','stationary']:
        work[r['split'],r['task'],k]+=int(r[k])
def pool(t):
    return ['manual','separate'] if t=='fusion' else ['full','byte','expert'] if t=='games' else 'full byte expert handcap simple axis'.split()
def bill(s,t,m):
    if m=='init' and s=='test':return charges[s,'opening',t]
    if m=='periodic':return sum(v for (p,g,k),v in charges.items() if p==s and k==t)
    if m=='offline':return sum(int(r['ns']) for r in dev if r['task']==t and r['method'] not in ('blank','duplicate'))
    return 0
details=[];summary=[];effects=[];noise=[]
for (s,t),groups in trials.items():
    allmethods=list(next(iter(groups.values())))
    conventional=pool(t)
    real=[m for m in allmethods if m in names and m!='blank']
    eligible=[m for m in allmethods if m not in ('duplicate','blank')]
    baseline='manual' if t=='fusion' else 'full'
    total=Counter();nodes=0;records={};aa=[];floor=0
    for g,d in groups.items():
        p=schema[s,t,g,baseline]
        nodes+=int(p['nodes'])
        y={m:med(a) for m,a in d.items()};total.update(y);records[g]=y
        best=min(real,key=y.get);floor+=y[best]
        diffs=[abs(x/v-1) for x,v in zip(d['duplicate'],d[baseline])]
        aa+=diffs
        noise.append(dict(split=s,task=t,group=g,aa_median=med(diffs),aa_max=max(diffs),flag=med(diffs)>.05))
        for m,v in d.items():
            r=schema[s,t,g,m]
            details.append(dict(split=s,task=t,group=g,method=m,choice=r.get('choice',m),roots=p['roots'],nodes=p['nodes'],
             ns=y[m],ns_node=y[m]/int(p['nodes']),min_ns=min(v),max_ns=max(v),winner=best,regret=y[m]/y[best]-1,
             paired_vs_direct=med([1-a/b for a,b in zip(v,d[baseline])]),pilot_ns=charges[s,g,t] if m=='periodic' else 0))
    winner=min(conventional,key=total.get);base=total[winner]
    print(s,t,nodes,winner,round(base/1e3,3),'oracle',round(floor/1e3,3),'AA %.2f%%'%(100*med(aa)))
    if s!='follow':assert nodes==work[s,t,'nodes']
    stats={m:[] for m in allmethods};pairs=defaultdict(list)
    if s in ('test','follow'):
        rng=random.Random(51005 if s=='follow' else 515009)
        target=[m for m in allmethods if m!='duplicate']
        for _ in range(3000):
            costs=dict.fromkeys(target,0.)
            for d in groups.values():
                n=len(d[baseline]);sel=rng.choices(range(n),k=n)
                for m in target:
                    v=d[m];costs[m]+=med([v[i] for i in sel])
            minimum=min(costs[k] for k in conventional)
            for m,y in costs.items():stats[m].append(1-y/minimum)
            tests=[('fused','separate'),('fused','manual')] if t=='fusion' else [('static','full'),('static','expert')] if t=='games' else [('static','autocap'),('autocap','handcap'),('factor','axis'),('factor','random'),('factor','byte'),('static','full'),('static','expert'),('node','static')]
            for m,b in tests:pairs[m,b].append(1-costs[m]/costs[b])
        for (m,b),v in pairs.items():
            l,h=bounds(v);effects.append(dict(split=s,task=t,candidate=m,against=b,saving=1-total[m]/total[b],lo=l,hi=h))
    for m in allmethods:
        cost=total[m];saving=1-cost/base;price=bill(s,t,m)
        low,high=bounds(stats[m]) if stats[m] else ('','')
        loo=[1-(cost-y[m])/min(total[b]-y[b] for b in conventional) for y in records.values()] if len(records)>1 else [saving]
        summary.append(dict(split=s,task=t,method=m,conventional=winner,ns=cost,ns_node=cost/nodes,saving=saving,
            low=low,high=high,vs_direct=1-cost/total[baseline],wins=sum(y[m]<y[winner] for y in records.values()),
            loo_min=min(loo),loo_max=max(loo),pilot_ns=price,repay=price/(base-cost) if price and cost<base else '',
            floor_ns=floor,aa=med(aa),near=sum(y[m]<=1.1*min(y[k] for k in real) for y in records.values())))
        if stats[m] and m in ('static','autocap','factor','fused','offline','init','periodic','blank'):
            print(' ',m,'%.3f us %.2f%% [%.2f,%.2f] wins %d pilot %.3f ms'%(cost/1e3,100*saving,100*low,100*high,summary[-1]['wins'],price/1e6))
    if s=='follow':
        g=list(groups);rng=random.Random(3711);game=[]
        for _ in range(3000):
            rows=rng.choices(g,k=len(g));q={m:sum(records[j][m] for j in rows) for m in ['static',*conventional]}
            game.append(1-q['static']/min(q[m] for m in conventional))
        print('follow game sensitivity',bounds(game))
save('cells',details);save('totals',summary);save('pairs',effects);save('noise',noise)
print('noisy',[(r['split'],r['task'],r['group'],round(r['aa_median'],3)) for r in noise if r['flag']])
print('test mixed',[(k,n) for (s,t,k),n in work.items() if s=='test' and t=='all'])
print('test partial',work['test','partial','asked'])
print('raw execution costs',[(s,sum(int(r['ns']) for r in raw)) for s,raw in [('dev',dev),('test',test),('follow',follow)]])
