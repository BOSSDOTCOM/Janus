from pathlib import Path
import subprocess as sp,sys,csv,time,statistics as st,json,os
from collections import Counter
common="key,capture,see,pv,hash,killer,history,combo,comboSEE,direct,skip,buy,simple,historical,parity"
out=Path('evidence')
def run(arm,d,e,n,m,path,model='-',trace=False):
    f=out/(path+'.csv')
    args=[str(Path('collect.exe').resolve()),arm,str(d),str(e),str(n),m,model]
    if trace:args.append(str(out/path))
    start=time.perf_counter()
    with f.open('xb') as log:sp.run(args,stdout=log,check=True,timeout=180)
    rows=list(csv.DictReader(f.open()))
    costs=Counter();elapsed=Counter()
    for x in rows:
        costs[x['method']]+=int(x['total'])
        elapsed[x['method']]+=int(x['ns'])
    assert n==0 or len(rows)==n*len(costs)
    print(path,round(time.perf_counter()-start,3),[(k,costs[k],round(elapsed[k]/1e6,2)) for k in costs],flush=True)
if __name__=='__main__':
    run('dev',4,0,0,common,'competition')
    for d,n in [(3,0),(4,0),(5,0),(6,8)]:
        run('train',d,0,n,'skip,buy',f'train{d}',trace=d==4)
        if d!=6:run('dev',d,0,0,'skip,buy',f'dev{d}')
    run('train',4,1,0,'skip,buy','trainalt')
    run('dev',4,1,0,'skip,buy','devalt')
