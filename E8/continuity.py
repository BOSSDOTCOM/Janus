import csv
from pathlib import Path
assert __debug__
total=[0]*6
for arm in ['test','natural','replica']:
    def get(d):
        values={}
        for x in csv.DictReader(open(f'../E7/evidence/{arm}{d}.csv')):
            if x['method'] in ('buy','skip'):
                values.setdefault(x['game'],{})[x['method']]=int(x['total'])
        return {k:v['skip']-v['buy'] for k,v in values.items()}
    a,b=get(4),get(5)
    assert a.keys()==b.keys()
    wins=[k for k in a if a[k]>0]
    result=[len(a),len(wins),sum(b[k]>0 for k in wins),sum(a[k] for k in wins),sum(b[k] for k in wins),sum(i>0 for i in b.values())]
    print(arm,result)
    total=[i+j for i,j in zip(total,result)]
print('n wins4 both gain4 gain5given4 wins5',total)
assert total[1:3]==[37,6] and total[4]==-437446
for d in (4,5):
    r=[x for x in csv.DictReader(open('../E7/analysis/attribution.csv')) if int(x['d'])==d]
    delta=[int(x['seeSkip'])-int(x['skip']) for x in r]
    print(d,len(r),sum(v<0 for v in delta),sum(delta),sum(delta)/sum(int(x['skip']) for x in r))
