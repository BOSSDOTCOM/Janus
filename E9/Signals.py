"""Post-trial descriptive replay only. No parameter is chosen on fresh outcomes."""
import csv
from collections import Counter, defaultdict
from pathlib import Path

def rows(name):
    with Path('shadow', name + '.csv').open() as f:
        yield from csv.DictReader(f)

arms = {r['game']: r['arm'] for r in rows('contexts')}
samples = defaultdict(Counter)
seen = set()
for r in rows('labels'):
    g = r['game']
    key = g, r['start']
    assert key not in seen
    seen.add(key)
    remaining, rank = int(r['d']), int(r['index']) + 1
    window = int(r['b']) - int(r['a'])
    assert int(r['width']) == 1 and window > 1
    # Valid at entry. No position identifier or outcome is a feature.
    bins = ['total', 'second' if rank == 2 else 'later',
            'shallow' if remaining < 3 else 'deep',
            'upTo64' if window <= 64 else 'wider']
    for b in bins:
        samples[arms[g], b].update(n=1, retry=int(r['retry']), backed=int(r['exact']),
                                     firstCost=int(r['cost']))
print('arm,feature,probes,retries,retryPct,backed,initialVisits')
for (a,b),s in sorted(samples.items()):
    print(a,b,s['n'],s['retry'],round(100*s['retry']/s['n'],3),s['backed'],s['firstCost'],sep=',')
