"""Decision probes. Fresh table per go and per teacher choice."""
from common import *
def scan(arm,indices,methods):
 pin(4)
 rng=random.Random(131331)
 with Client() as a,Client(exp) as b,teacher() as sf:
    for c in [a,b]:c.query('startpos','depth 4')
    for i in indices:
        t=data(arm+'.json')['records_selected'][i];p=t['moves'];board0=board(p)
        f=f'scan/{arm}/{i}.json'
        order=rng.sample(methods,len(methods))
        if (home/f).exists():continue
        tests={m:{} for m in order}
        for step,mode in enumerate(['d','t','r','n']):
            for m in (order[::-1] if step in (1,3) else order):
                c=a if m=='A' else b
                if c==b:c.set(Model='BCDEFG'.index(m)+7)
                c.set(Diagnostics=str(mode=='n').lower())
                result=query(c,p,dict(d='depth 4',n='nodes 30000',t='movetime 12',r='movetime 12')[mode])
                tests[m][mode]=result
        if 'B' in tests:
            for mode in ['d','n']:
                x,y=[tests[k][mode]['iters'][-1] for k in 'AB']
                assert all(x[j]==y[j] for j in ['score','pv','n'])
        alt={}
        for q,ms in [(2,12),(4,15)]:
            a.set(Tactical=q,Diagnostics='false')
            alt[str(ms)]=query(a,p,f'movetime {ms}')
        u={r['move'] for v in tests.values() for r in v.values()}|{r['move'] for r in alt.values()}
        labels={}
        for n in ([8000] if arm=='dev' else [12000,40000]):
            free=label(sf,board0,n)
            u.add(free['pv'][0])
            labels[n]=dict(free=free,forced={m:label(sf,board0,n,m) for m in sorted(u)})
        write(f,dict(tests=tests,labels=labels,alt=alt))
        print(arm,i,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='dev':scan('dev',range(18,72),'ABCDEFG')
 else:
    for arm,n in [('test',64),('rep',50)]:scan(arm,range(n),'ABCDEFG')
