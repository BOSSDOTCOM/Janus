"""Independent second code layout and architecture checks, no timed inference."""
from common import *
pin(4)
with Client(home/'bin/portable.exe') as c:
 for arm,n in [('test',64),('rep',50)]:
    for j,k in enumerate('BCDEFG',7):
        c.set(Model=j)
        for i,t in enumerate(data(arm+'.json')['records_selected'][:n]):
            r=query(c,t['moves'],'depth 4')['iters'][-1]
            old=data(f'scan/{arm}/{i}.json')['tests'][k]['d']['iters'][-1]
            assert all(r[f]==old[f] for f in ['score','kind','n','pv'])
    print(arm,n*6,'D4 identical portable vs native')
