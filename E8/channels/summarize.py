"""Reconstruct every intervention and compare ordinary endpoints against E7 training anchors."""
from itertools import permutations
from collections import Counter
from pathlib import Path
import csv

assert __debug__
def stream(p):
    with open(p,encoding='utf-8-sig') as f:
        yield from csv.DictReader(f)
id_order=[r.split('|')[1] for r in Path('../data/train.txt').read_text().splitlines()[:128]]
anchors={(r['game'],int(r['d']),r['method']):tuple(int(r[c]) for c in ['value','key','n']) for r in stream('../raw/anchors.csv') if r['method'] in ('skip','buy')}
rows={}
for row in stream('results.csv'):
    ident=row['game'],int(row['d']),int(row['mask'])
    assert ident not in rows
    rows[ident]={k:int(v) for k,v in row.items() if k not in ('game','group')}
assert len(rows)==4096
fields=['game','d','skip','buy','acquire','gross','net','pv24','tt24','killer24','history24','ttOldPv4','ttNewPv4','oldRoot','newRoot']
out=[]
for d in (4,5):
    arms=['PV','TT','killer','history']
    aggregate=[]
    for g in id_order:
        r=[rows[g,d,m] for m in range(16)]
        a=r[0]
        assert all((x['prefix'],x['acquire'],x['score'])==(a['prefix'],a['acquire'],a['score']) for x in r)
        for method,z in [('skip',0),('buy',15)]:
            total=a['prefix']+r[z]['visits']+(a['acquire'] if z else 0)
            assert anchors[g,d,method]==(a['score'],r[z]['key'],total),(g,d,method)
        cnt=[x['visits'] for x in r]
        allocation=[0]*4
        for order in permutations(range(4)):
            mask=0
            for j in order:
                new=mask|(1<<j)
                allocation[j]+=cnt[mask]-cnt[new]
                mask=new
        gross=cnt[0]-cnt[15]
        assert sum(allocation)==24*gross
        def gain(j):return sum(cnt[j+x]-cnt[j+x+2] for x in (0,4,8,12))
        entry=dict(zip(fields,[g,d,a['prefix']+cnt[0],a['prefix']+a['acquire']+cnt[15],a['acquire'],gross,gross-a['acquire'],*allocation,gain(0),gain(1),a['oldpv'],a['newpv']],strict=True))
        aggregate.append(entry)
        out.append(entry)
    print('depth',d,'roots',len(aggregate),'changed PV',sum(x['oldRoot']!=x['newRoot'] for x in aggregate))
    for k in fields[2:-2]:
        divisor=24 if k.endswith('24') else 4 if k.endswith('4') else 1
        print(k,'sum',round(sum(x[k] for x in aggregate)/divisor,2),'positive',sum(x[k]>0 for x in aggregate),'negative',sum(x[k]<0 for x in aggregate))
    print('TT interaction',sum(x['ttNewPv4']-x['ttOldPv4'] for x in aggregate)/4)
    for m in range(16):
        group=[rows[g,d,m] for g in id_order]
        delta=[x['visits']-x['ttVisits'] for x in group]
        assert all(x['conflicts'] or (x['visits']==x['ttVisits'] and x['key']==x['ttKey']) for x in group)
        print('mask',m,'total',sum(x['visits'] for x in group),'conflicting games',sum(x['conflicts']>0 for x in group),
              'first ply',dict(Counter(x['firstPly'] for x in group if x['conflicts'])),
              'TT first gain',sum(delta),'positive',sum(v>0 for v in delta),'negative',sum(v<0 for v in delta),
              'changed key',sum(x['key']!=x['ttKey'] for x in group))
with open('attribution.csv','w',newline='') as f:
    wr=csv.DictWriter(f,fields)
    wr.writeheader()
    wr.writerows(out)
