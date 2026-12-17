"""Check held-out structural rows and retrospective opportunity. No tuning."""
from ledger import *

def rows(arm,d,e=0,a=0):
    return [i for i in groups[arm] if (i,d,e,a,1,1024) in data]
def field(g,d,m,k,e=0,a=0,s=1024):
    return [int(data[i,d,e,a,m,s][k]) for i in g]
def report(arm,d,e,a,count):
    g=rows(arm,d,e,a)
    assert len(g)==count
    def x(m,k='n'):return field(g,d,m,k,e,a)
    def n(m,k='n'):return sum(x(m,k))
    if d in (4,5) and a==e==0:
        assert all(data[i,d,e,a,m,1024]['pv']==data[i,d,e,a,99,1024]['pv'] and digest(data[i,d,e,a,m,1024])==digest(data[i,d,e,a,99,1024]) for i in g for m in [1,4,5,6,22,24] if (i,d,e,a,m,1024) in data)
        assert x(99)==x(1)==x(6)==x(24) and x(7)==x(2)
    methods=[m for m in range(26) if all((i,d,e,a,m,1024) in data for i in g)]
    print(arm,d,e,a,len(g),[(m,n(m)) for m in methods])
    print('stores/unused/once/many, used/cross/older, merged, % unused and cross',*[n(1,k) for k in 'stores unused once many used cross older merged'.split()],round(100*n(1,'unused')/n(1,'stores'),3),round(100*n(1,'cross')/n(1,'used'),3))
    if 0 in methods:
        dual=n(0)-n(1)
        print('dual saves % vs M0, latest/path as % of gain',round(pct(n(0),n(1)),3),*[round(100*(n(0)-n(m))/dual,3) for m in [2,3]])
        assert x(24)==x(1) if 24 in methods else True
        extra=[x-y for x,y in zip(x(2),x(1))]
        print('extra latest visits total/min/max, count latest better/tied/worse',sum(extra),min(extra),max(extra),sum(t<0 for t in extra),extra.count(0),sum(t>0 for t in extra))
        if 9 in methods:print('games M9 changes n',sum(b!=t for b,t in zip(x(1),x(9))))
        if d==5 and e==a==0:
            contrast(g,x(0),x(1))
            contrast(g,x(1),x(2))
            contrast(g,x(3),x(2))
            for ms in ([1,2],[1,2,3,8,9]):
                best=min(map(n,ms));oracle=sum(min(z) for z in zip(*(x(m) for m in ms)))
                print('visit hindsight',ms,best,oracle,round(pct(best,oracle),4))
            print('severe games vs M0',[(m,sum(v>=2*u and v>=u+5000 for u,v in zip(x(0),x(m)))) for m in methods])
            G=g[:16];spec=[(1,89),(2,89),(4,409),(5,682)]+[(m,680) for m in range(14,22)]+[(m,1024) for m in (22,24,6,7,9)]
            vals={(m,w):sum(field(G,d,m,'n',s=w)) for m,w in spec}
            print('budget 16 KiB aggregate visits',sorted(vals.items(),key=lambda kv:kv[1]))
            for w in (256,1024,8192):
                print('slot comparison',w,[(m,sum(field(G,d,m,'n',s=w))) for m in [6,7]])
if __name__=='__main__':
    data=ledger()
    for arm in ('test','replica'):
        for d,n in [(4,128),(5,128),(6,32),(7,6)]:report(arm,d,0,0,n)
        for ev in (1,2):report(arm,5,ev,0,32)
        for a in (1,2,3):report(arm,5,0,a,16)
    report('stress',4,0,0,32)
