from lib import *
pin(10)
with teacher() as e:
 for arm,n in [('test',64),('rep',50)]:
    for i in range(n):
        s=data(f'scan/{arm}/{i}.json')
        a,b=[s['tests'][m]['t']['move'] for m in 'CD']
        if a==b:continue
        path=data(arm+'.json')['records_selected'][i]['moves']
        f=f'old/{arm}{i}.json'
        if (root14/f).exists():continue
        save(f,{m:label(e,board(path),200000,m) for m in (a,b)})
