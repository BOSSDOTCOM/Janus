import csv,time,subprocess as sp,sys
from pathlib import Path
from collections import Counter
assert __debug__
usual=list(range(13))+[100,101,102,103]
def sample(arm,tag,d,n,methods,ev=0,pvs=0):
    target=Path('raw',tag+'.csv')
    if not target.exists():
        tmp=target.with_suffix('.partial')
        exe='../out/collect8.exe' if tag in ('train4','train5','grammar') else '../out/second.exe'
        cmd=[exe,arm,str(d),str(n),str(ev),str(pvs),','.join(map(str,methods))]
        t=time.perf_counter()
        with tmp.open('xb') as f:sp.run(cmd,check=True,stdout=f,timeout=300)
        print(tag,round(time.perf_counter()-t,3),'s',flush=True)
        tmp.rename(target)
    totals=Counter()
    rows=list(csv.DictReader(target.open()))
    assert len(rows)==len(methods)*n and set(int(x['method']) for x in rows)==set(methods)
    for x in rows:totals[x['method']]+=int(x['n'])
    print(tag,sorted(totals.items(),key=lambda x:x[1]),flush=True)
if __name__=='__main__':
    sample('train','grammar',4,256,[0,1,2,3]+list(range(20,44)))
    sample('train','train4',4,1024,usual)
    sample('train','train5',5,192,usual[:10])
