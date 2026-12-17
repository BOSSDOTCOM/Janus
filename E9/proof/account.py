"""Verify labels and reconstruct paired local vs whole costs. No oracle at deployment."""
from pathlib import Path
import csv,sys,statistics,collections
assert __debug__
home=Path(__file__).resolve().parent
dest=home/sys.argv[1]
def records(name):
    for row in csv.DictReader((dest/(name+'.csv')).open()):
        yield row['game'],int(row['d']),int(row['pvs']),{k:int(v) if k not in ('game','policy') else v for k,v in row.items()}
games=[line.split('|')[1] for line in (home.parents[1]/'E8/data/train.txt').read_text().splitlines()]
sites=collections.defaultdict(dict)
labels=collections.defaultdict(list)
for g,d,p,r in records('sites'):
    assert r['policy'] not in sites[d,p,g]
    sites[d,p,g][r['policy']]=r
for g,d,p,r in records('candidates'):labels[d,p,g].append(r)
def summarize(d,p,writer):
    n=sum((i,j)==(d,p) for i,j,g in sites)
    assert n in {4: [128],5:[80],6:[4,8]}[d]
    totals=collections.Counter()
    proofRatio=[];deltas=[];opportunity=[]
    print(f'D{d} {"PVS" if p else "AB"} n={n}')
    for g in games[:n]:
        rows=sites[d,p,g]
        c=labels[d,p,g];ref=rows['base']
        assert len(c)==ref['legal'] and len({x['key'] for x in c})==len(c)
        totals['visits']+=ref['n']
        if not c:continue
        totals['eligible']+=1
        totals['candidates']+=len(c)
        lo,hi=ref['alpha'],ref['beta']
        assert lo==(hi-1 if p else -32000)
        sufficient=[x for x in c if x['exact']>=hi]
        price='nullVisits' if p else 'wideVisits'
        for i,x in enumerate(c):
            assert x['rank']==i+1
            for f in ['fullVisits','nullVisits','wideVisits','proofVisits']:totals[f]+=x[f]
            for q in ['nullScore','wideScore']:
                if x[q]>=hi:assert hi<=x[q]<=x['exact']
                else:assert x['exact']<=x[q]<hi
            if x['wideScore']<hi:assert x['wideScore']==x['exact']
        expected={'base':c[0],'check':next((x for x in c[:4] if x['check']),c[0]),
                  'degree':min(c[:4],key=lambda x:x['degree'])}
        if sufficient:
            peak=max(x['exact'] for x in sufficient)
            def top(s,f):
                return min(s,key=lambda x:(-x['exact'],x[f],x['key']))
            def fastest(s,f):
                return min(s,key=lambda x:(x[f],x['key']))
            expected.update(first=sufficient[0],strong=top(sufficient,price),cheap=fastest(sufficient,price))
            C,H=expected['cheap'],expected['strong']
            strict=C[price]<H[price]
            if strict:assert C['exact']<H['exact']
            assert ref['cut']==sufficient[0]['key']
            totals['cutSites']+=1;totals['proofs']+=len(sufficient);totals['multi']+=len(sufficient)>=2
            totals['strict']+=strict
            totals['equalProofCost']+=sum(x[price]==C[price] for x in sufficient)>1
            totals['equalMax']+=sum(x['exact']==peak for x in sufficient)>1
            totals['firstCut']+=c[0]['exact']>=hi
            totals['firstCheapest']+=sufficient[0][price]==C[price]
            totals['windowDiff']+=sum(x['nullVisits']!=x['wideVisits'] for x in sufficient)
            totals['switch']+=fastest(sufficient,'nullVisits')['key']!=fastest(sufficient,'wideVisits')['key']
            proofRatio.append(max(x[price] for x in sufficient)/C[price])
            totals['doubleCost']+=proofRatio[-1]>=2
            totals['quarterStrong']+=4*C[price]<=H[price]
            totals['baseLocalOnCuts']+=ref['local']
            totals['baseOnCuts']+=ref['n']
            totals['differentTT']+=rows['cheap']['tt']>0
            totals['differentKillers']+=rows['cheap']['killers']>0
            totals['differentHistory']+=rows['cheap']['history']>0
            delta=rows['strong']['n']-rows['cheap']['n']
            deltas.append(delta)
            opportunity.append(ref['n']-rows['cheap']['n'])
            totals['signReversal']+=strict and delta<0
            totals['localUpWholeDown']+=ref['local']>C[price] and opportunity[-1]<0
            totals['cheapUnhelpful']+=opportunity[-1]<0
            totals['cheapHelpful']+=opportunity[-1]>0
            totals['perfectSkip']+=max(0,opportunity[-1])
        else:
            assert ref['cut']==-1
        assert expected.keys()==rows.keys()
        for action,r in rows.items():
            assert (ref['value'],ref['child'],ref['prefix'],lo,hi,ref['legal'])==(r['value'],r['child'],r['prefix'],r['alpha'],r['beta'],r['legal'])
            first=expected[action]
            assert first['key']==r['first'] and first[price]==r['firstN']
            assert bool(sufficient)==(r['cut']>=0)
            assert (r['cut']==r['first'])==(first['exact']>=hi)
            assert r['count']==r['legal'] # E8 finish reports generated count
            if r['first']==r['cut']:assert r['local']==first[price]
            if r['first']==ref['first']:
                assert all(ref[k]==r[k] for k in ('n','ev','move','retries','local','count','cut','firstN','calls'))
            if action in ('check','degree','base'):
                totals[action+'Wins']+=r['n']<ref['n']
                totals[action+'Trial']+=r['first']!=ref['first']
                totals[action+'First']+=r['first']==r['cut']
                totals[action+'Cheapest']+=bool(sufficient) and first['exact']>=hi and first[price]==expected['cheap'][price]
                totals[action+'Tests']+=r['tests']
            local=ref['local']-r['local']
            net=ref['n']-r['n']
            totals[action+'Local']+=r['local']
            totals[action+'Gain']+=net
            totals[action+'Whole']+=r['n']
            totals[action+'RetryGain']+=ref['retries']-r['retries']
            writer.writerow((g,d,p,action,r['child'],lo,hi,r['legal'],r['prefix'],r['first'],first['rank'],first['check'],first['degree'],first['exact'],len(sufficient),int(r['first']==r['cut']),int(bool(sufficient) and first['exact']>=hi and first[price]==expected['cheap'][price]),r['value'],local,net-local,net,ref['ev']-r['ev'],ref['retries']-r['retries']))
    print(dict(totals))
    print('proof cost ratio max / min median',statistics.median(proofRatio),'max',max(proofRatio))
    print('H minus C entire cost',sum(deltas),'LOO',sum(deltas)-max(deltas),sum(deltas)-min(deltas))
    print('Base minus C entire cost',sum(opportunity),'LOO',sum(opportunity)-max(opportunity),sum(opportunity)-min(opportunity))
    return dict(d=d,pvs=p,roots=n,**totals)
with (dest/'effects.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow('game d pvs action child alpha beta legal prefix first rank check degree value proofs witness cheapest rootScore localSaved laterSaved totalSaved evaluationsSaved retriesSaved'.split())
    by=[summarize(d,p,writer) for d,p in [(4,1),(5,1),(6,1),(4,0),(5,0)]]
with (dest/'summary.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,list(by[0]))
    w.writeheader();w.writerows(by)
