"""One frozen structural campaign. Refuse pre-existing results."""
from explore import *
model='fit/policy.txt'
grid='skip,buy,axiom,direct,combo,comboSEE,capture,pv,hash,killer,history,see,simple,historical,parity,random,key'
compact='skip,buy,axiom,direct,simple,historical,parity,random'
for arm in ['test','natural','replica']:
    run(arm,4,0,0,grid,arm+'4',model,True)
    for d in (3,5,6):
        run(arm,d,0,8 if d==6 else 0,compact,arm+str(d),model)
    run(arm,4,1,0,compact,arm+'alt',model)
    for d,n in [(3,0),(4,24)]:
        with (out/f'inside_{arm}{d}.csv').open('xb') as f:
            sp.run([str(Path('inside.exe').resolve()),arm,str(d),str(n or 10000)],stdout=f,check=True,timeout=120)
