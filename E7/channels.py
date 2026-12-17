import itertools,csv,collections,sys
from pathlib import Path
sys.path.insert(0,'../axiom')
from acquisition import pairs,save
assert __debug__
raw=collections.defaultdict(dict)
for x in csv.DictReader(open(sys.argv[1])):
    game=x.pop('game');r={k:int(v) for k,v in x.items()}
    raw[r['d'],game][r['mode'],r['mask']]=r
rows=[]
for d in [4,5]:
    for r in pairs(Path('evidence')/f'train{d}.csv'):
        group=raw[d,r['game']]
        assert len(group)==18 and {a['score'] for a in group.values()}=={r['score']}
        for k,m in [('skip',0),('buy',15)]:
            c=group[0,m]
            assert c['key']==r[k+'Key'] and c['prefix']==r['prefix'] and c['price']==r['acquisition']
            assert c['prefix']+c['last']+(c['price'] if m else 0)==r[k]
        def last(mask):return group[0,mask]['last']
        parts=[0]*4
        for seq in itertools.permutations(range(4)):
            m=0
            for i in seq:
                parts[i]+=last(m)-last(m|1<<i)
                m|=1<<i
        assert sum(parts)==24*r['gross']
        a,b=group[2,0],group[2,15]
        rows.append(dict(game=r['game'],d=d,gross=r['gross'],price=r['acquisition'],skip=r['skip'],buy=r['buy'],
            **dict(zip(('pv24','tt24','killer24','history24'),parts)),
            bestSubsetWithPrice=last(0)-min(last(k) for k in range(1,16))-r['acquisition'],
            seeSkip=a['prefix']+a['last'],seeBuy=b['prefix']+b['last']+b['price']))
    cohort=rows[-128:]
    print(d,{k:round(sum(x[k] for x in cohort)/(24 if k.endswith('24') else 1),2) for k in cohort[0] if k not in ('d','game')})
    print('pure mix gross',sorted((sum(v[0,0]['last']-v[0,m]['last'] for (depth,g),v in raw.items() if depth==d),m) for m in range(16)))
    print('signs',[(k,sum(x[k]>0 for x in cohort),sum(x[k]<0 for x in cohort)) for k in ('pv24','tt24','killer24','history24')])
save(sys.argv[2],rows)
