"""Partition every M1 outer query visit by the move rank that incurred it."""
import csv, sys
from collections import Counter,defaultdict

def rows(file):
    with open(file) as f:
        yield from csv.DictReader(f)

totals=defaultdict(Counter)
cells=defaultdict(Counter)
fields=['scouts','retry','backed','outerAttempts','outerProbe','outerRetry']
for r in rows(sys.argv[1] if len(sys.argv)>1 else 'ranks.csv'):
    key=r['arm']+r['depth']
    v=Counter({k:int(r[k]) for k in fields})
    totals[key,r['game']].update(v)
    for b in ['second' if int(r['second']) else 'later',
              'wide' if int(r['wide']) else 'medium',
              'deep' if int(r['d'])>=3 else 'shallow']:
        cells[key,b].update(v)
for arm in ['test4','replica4','test5','replica5']:
    for row in rows('raw/'+arm+'.csv'):
        if row['method']!='1': continue
        x=totals.pop((arm,row['game']))
        for k in ['scouts','retry','outerProbe','outerRetry','backed']:
            assert x[k]==int(row['known' if k=='backed' else k]),(arm,row['game'],k,x)
assert not totals
print('group,criterion,'+','.join(fields)+',retryPct,avgOuterRetry')
for (k,b),c in sorted(cells.items()):
    print(k,b,*[c[f] for f in fields],round(c['retry']*100/c['scouts'],2),
          round(c['outerRetry']/c['outerAttempts'],1) if c['outerAttempts'] else '',sep=',')
