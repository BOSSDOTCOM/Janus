"""Second accounting formulation, independent direct sums and subset weights."""
import csv,os
from math import comb
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
assert __debug__
def rows(p):
    with open(p) as f:return list(csv.DictReader(f))
cases=rows('labels.csv')
seen=set()
for arm in ['test','replica']:
    for depth in [4,5,6]:
        original={r['game']:r for r in rows('../../E9/raw/'+arm+str(depth)+'.csv') if r['method']=='8'}
        logs=rows('traces/'+arm+str(depth)+'.csv')
        for r in logs:
            ref=original[r['game']]
            assert ref['value']==r['score']
            if r['rule']==r['mask']=='0':assert ref['n']==r['n'] and ref['pv']==r['pv']
        for c in cases:
            if arm!=c['arm'] or int(c['depth'])!=depth:continue
            token=arm,depth,c['game']
            assert token not in seen
            seen.add(token)
            data=[r for r in logs if r['game']==c['game'] and r['rule']=='0']
            v={int(r['mask']):int(r['n']) for r in data}
            assert int(c['hit'])==v[0] and int(c['recompute'])==v[-1]
            assert v[-1]-v[31]==int(c['extra'])>0
            assert v[-1]-v[0]==int(c['saving']) and v[31]-v[0]==int(c['later'])
            if v[31]==v[0]:continue
            active=[]
            for bit,name in zip([1,2,4,8,16],['move','killers','quiet','table','return']):
                scaled=0
                for k in range(32):
                    if k&bit:continue
                    contrast=v[k+bit]-v[k]
                    if contrast:active.append(name)
                    scaled+=contrast*24//comb(4,k.bit_count())
                assert scaled==int(c[name+'120'])
            if v[-1]<v[0]:
                print('harm',arm,depth,c['game'],'local',c['extra'],'net',c['saving'],'active',sorted(set(active)))
            assert 'return' not in active
assert len(seen)==len(cases)
for d in [4,5,6]:
    a=[r for r in cases if int(r['depth'])==d]
    print('D',d,'sites',len(a),'high hit extra one later changed gross saving price',*[sum(int(x[k]) for x in a) for k in ['high','hit','extra']],
          sum(x['extra']=='1' for x in a),sum(x['later']!='0' for x in a),sum(int(x['saving']) for x in a),
          sum(int(x['saving']) for x in a if int(x['saving'])<0))
for x in rows('proxies.csv'):
    data=rows('traces/'+x['arm']+x['depth']+'.csv')
    base=sum(int(r['n']) for r in data if r['rule']==r['mask']=='0')
    price=sum(int(r['n']) for r in data if r['rule']==x['rule'] and r['mask']=='0')
    assert price==int(x['visits']) and base-price==int(x['saving'])
print('PASS',len(seen),'paired substitutions, permutation accounting, proxy totals')
