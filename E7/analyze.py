"""Offline E7 analysis. Positive gain always means less work. Standard library only."""
from pathlib import Path
import csv,math,random,statistics as st,hashlib,sys,json
from collections import defaultdict,Counter
sys.path.insert(0,'../axiom')
from acquisition import pairs,save,leaf,keys
assert __debug__
src=Path('evidence')
out=Path(sys.argv[1] if sys.argv[1:] else 'analysis')
out.mkdir(exist_ok=True)
model=json.loads(Path('fit/model.json').read_text())
tables=defaultdict(list)
def record(name,**kw):tables[name].append(kw)
def read(file):
    with (src/file).open() as f:return list(csv.DictReader(f))
def quant(a,q):
    v=sorted(a);i=(len(v)-1)*q;j=int(i)
    return v[j]+(v[math.ceil(i)]-v[j])*(i-j)
def interval(a):return dict(lo=quant(a,.025),hi=quant(a,.975))
def reduction(s,b):return 100*(s-b)/s
def rank(x):
    y=sorted(x)
    ranks={z:y.index(z)+(y.count(z)-1)*.5 for z in y}
    return [ranks[i] for i in x]
def corr(a,b):
    if len(set(a))<2 or len(set(b))<2:return ''
    return round(st.correlation(rank(a),rank(b)),4)
def draws(rows):
    groups=defaultdict(list)
    for i,r in enumerate(rows):groups[r['group']].append(i)
    rng=random.Random(7407)
    return [[i for g in groups.values() for i in rng.choices(g,k=len(g))] for _ in range(5000)]
def concentration(label,kind,values):
    ordered=sorted((max(0,v) for v in values),reverse=True)
    n=len(ordered);total=sum(ordered);p=sum(v>0 for v in ordered)
    def share(k):return round(100*sum(ordered[:k])/total,4) if total else ''
    for pct in [.1,1,5,10,25]:
        k=math.ceil(n*pct/100)
        record('concentration',sample=label,kind=kind,n=n,wins=p,positive=total,pct=pct,k=k,share=share(k),
            amongK=math.ceil(p*pct/100),amongShare=share(math.ceil(p*pct/100)),floor=min(100,100*k/p) if p else '')
    if kind=='root':
        for i in range(n+1):record('curves',sample=label,roots=i,n=n,pct=100*i/n,share=share(i))
def structural(arm,d):
    label=arm+d
    if not (src/(label+'.csv')).exists():return
    rows=list(pairs(src/(label+'.csv')))
    raw=defaultdict(dict)
    for x in read(label+'.csv'):raw[x['method']][x['game']]=x
    n=len(rows);base=sum(r['skip'] for r in rows);net=sum(r['gain'] for r in rows)
    pred=model['rankers']
    for r in rows:
        r['action']=leaf(model['nodes'],r)['act']
        r['chosen']=r['skip']-r['action']*r['gain']
        r['priorChoiceDiffers']=r.pop('priorWrong')
        for k,v in pred.items():r['pred_'+k]=leaf(v,r)['mean']
        for m in ('skip','buy'):
            a=raw[m][r['game']]
            r[m+'PV']=a['pv'];r[m+'first']=a['first'];r[m+'cuts']=a['cutoffs']
        if 'axiom' in raw:
            a=raw['axiom'][r['game']];b=raw['buy' if r['action'] else 'skip'][r['game']]
            assert int(a['buy'])==r['action'] and all(a[k]==b[k] for k in 'token key total pv score generated ev'.split())
        record('labels',sample=label,**r)
    concentration(label,'root',[r['gain'] for r in rows])
    pos=sum(max(r['gain'],0) for r in rows)
    action=[r for r in rows if r['action']]
    record('economics',sample=label,n=n,skip=base,buy=base-net,prefix=sum(r['prefix'] for r in rows),
        gross=sum(r['gross'] for r in rows),acquisition=sum(r['acquisition'] for r in rows),
        improvedFinal=sum(r['gross']>0 for r in rows),wins=sum(r['positive'] for r in rows),losses=sum(r['gain']<0 for r in rows),
        opportunity=pos,ceiling=100*pos/base,bestFixedCeiling=reduction(min(base,base-net),base-pos),
        peak=max(r['gain'] for r in rows),worst=min(r['gain'] for r in rows),active=len(action),
        effective=sum(r['positive'] for r in action),activeGain=sum(r['gain'] for r in action),
        activePrice=sum(r['acquisition'] for r in action),randomExpected=net*len(action)/n,
        cost90=quant([r['skip'] for r in rows],.9),costMax=max(r['skip'] for r in rows))
    if arm in ('test','replica','natural'):
        bs=draws(rows)
        for k in keys+['pred_'+k for k in pred]+['skip']:
            x=[r[k] for r in rows]
            record('predict',sample=label,feature=k,**{t:corr(x,[r[t] for r in rows]) for t in ['skip','gain','positive','gross']})
        for k in list(pred)+['oracle','random']:
            ordered=sorted(rows,key=lambda r:(-r['pred_'+k if k in pred else 'gain'],hashlib.sha256(r['game'].encode()).digest()))
            for pct in (1,5,10,25,50,100):
                count=math.ceil(n*pct/100)
                a=ordered[:count]
                def tot(f):return sum(r[f] for r in a) if k!='random' else count/n*sum(r[f] for r in rows)
                record('budgets',sample=label,score=k,pct=pct,k=count,price=tot('acquisition'),wins=tot('positive'),
                    net=tot('gain'),saving=100*tot('gain')/base)
        for g in dict.fromkeys(r['group'] for r in rows):
            a=[r for r in rows if r['group']==g]
            record('strata',sample=label,group=g,n=len(a),**{k:sum(r[k] for r in a) for k in ['skip','buy','positive','action','chosen']})
        for name,results in raw.items():
            seq=[results[r['game']] for r in rows]
            def total(k):return sum(int(a[k]) for a in seq)
            costs=[int(a['total']) for a in seq]
            def histogram(f):return '.'.join(str(sum(v)) for v in zip(*[[int(q) for q in a[f].strip('.').split('.')] for a in seq]))
            record('census',sample=label,method=name,unused=total('generated')-total('edges'),
                **{k:total(k) for k in 'total qn ev generated edges cutoffs first hits probes see scored stand exact low high'.split()},
                **{k:histogram(k) for k in ['ranks','widths','depths']})
            for comparator in (['skip','axiom'] if d=='4' else ['skip']):
                if comparator==name:continue
                s=[int(raw[comparator][r['game']]['total']) for r in rows]
                b=sum(s);c=sum(costs)
                loo=[reduction(b-i,c-j) for i,j in zip(s,costs)]
                ci=interval([reduction(sum(s[i] for i in draw),sum(costs[i] for i in draw)) for draw in bs])
                record('policies',sample=label,base=comparator,method=name,cost=c,buys=total('buy'),gain=b-c,savings=reduction(b,c),
                    **ci,omitMin=min(loo),omitMax=max(loo),worstPenalty=max(j-i for i,j in zip(s,costs)))
for arm in ['train','dev','test','natural','replica']:
    for d in ['3','4','5','6','alt']:structural(arm,d)
for path in sorted(src.glob('inside_*.csv')):
    rows=read(path.name)
    local=[int(r['localGain']) for r in rows];whole=[int(r['totalGain']) for r in rows]
    assert all(y-x==int(r['afterGain']) for x,y,r in zip(local,whole,rows))
    concentration(path.stem,'local',local)
    record('internal',sample=path.stem,n=len(rows),local=sum(local),wins=sum(x>0 for x in local),grossPositive=sum(max(x,0) for x in local),
        base=sum(int(r['baseLocal']) for r in rows),wholeWins=sum(y>0 for y in whole),
        flips=sum((x>0)!=(y>0) for x,y in zip(local,whole)),spill=sum(x!=y for x,y in zip(local,whole)),
        changed=sum(r['oldReply']!=r['newReply'] for r in rows),maxLocal=max(local),worstLocal=min(local))
for layout in [0,1]:
    main=read(f'main{layout}.csv')
    for kind in ['AA','AB']:
        savings=[];a=[];b=[];single=[];legs=[]
        for block in range(24):
            rows=[r for r in main if r['kind']==kind and int(r['block'])==block]
            assert ''.join(x['label'] for x in rows) in ('ABBA','BAAB')
            assert all(x['begin']==x['end']=='4' for x in rows)
            def sums(k,l,rs=rows):return sum(int(x[k]) for x in rs if x['label']==l)
            single.append(abs(reduction(sums('ns','A',rows[:2]),sums('ns','B',rows[:2]))))
            a.append(sums('ns','A')/2e6);b.append(sums('ns','B')/2e6)
            legs.extend(int(x['ns'])/1e6 for x in rows)
            savings.append(reduction(a[-1],b[-1]))
            record('blocks',layout=layout,kind=kind,block=block,a=a[-1],b=b[-1],saving=savings[-1],
                cpuA=sums('cpu_ns','A')/2e6,cpuB=sums('cpu_ns','B')/2e6,cyclesA=sums('cycles','A')/2,cyclesB=sums('cycles','B')/2)
        rng=random.Random(7481)
        ci=interval([st.median(rng.choices(savings,k=24)) for _ in range(10000)])
        record('timing',layout=layout,kind=kind,A=st.median(a),B=st.median(b),saving=st.median(savings),**ci,
            absolute=st.median(map(abs,savings)),single=st.median(single),medianLeg=st.median(legs),p95=quant(legs,.95))
    grid=defaultdict(list)
    for r in read(f'grid{layout}.csv'):
        if int(r['block'])>=0:grid[r['split'],r['policy']].append(int(r['ns'])/1e6/int(r['reps']))
    for (arm,m),times in grid.items():
        assert len(times)==4
        v=st.median(times)
        record('grid',layout=layout,arm=arm,policy=m,ms=v,minimum=min(times),maximum=max(times),saving=reduction(st.median(grid[arm,'skip']),v))
for name,records in tables.items():save(out/(name+'.csv'),records)
print('Recomputed', {k:len(v) for k,v in tables.items()})
