"""Symmetric two-way accounting of replay prices. No statistical decisions."""
from evidence20 import *
import tape20 as t
def flatten(a):
    rows={}
    for v in t.blocks.read(t.name(a)):
        k=(a,v['i'])
        assert k not in rows
        time={}
        for z in v['origins']:
            user=z['key']
            g=defaultdict(list)
            for j,y in z['prices']:g[j].append(y)
            time[user]=[sum(v)/2 for j,v in sorted(g.items())]
            for j,v in g.items():
                assert len(v)==2
                time[user,j]=v
            time[user,'err']=z['scores']
            time[user,'calls']=z['evals']
        rows[k]=time
    assert len(rows)==len(t.indices(a))
    return rows
def analyze(rows):
    def interval(cost):
        z=uncertainty((k,0,cost(v)*1e-3) for k,v in rows.items())
        return [z['mean'],z['interval']]
    def reduction(n,d):
        q=ratio([(k,0,n(v),d(v)) for k,v in rows.items()])
        return [q['mean'],q['interval']]
    prices={};checks={};decomposition={}
    for j,source in enumerate(t.modes[:3]):
        prices[source]={p:interval(lambda v:v[j][z]) for z,p in enumerate(t.modes)}
        calls=sum(v[j,'calls'] for v in rows.values())
        checks[source]=dict(calls=calls,readouts={p:[sum(v[j,'err'][z][k] for v in rows.values()) for k in [0,1]] for z,p in enumerate(t.modes[:3])},
            repeat=reduction(lambda v:v[j][1],lambda v:v[j][4]),diagonal=reduction(lambda v:v[j][j],lambda v:v[j][5]),
            vsBare=reduction(lambda v:v[j][3],lambda v:v[j][j]),traceBytes=calls*4)
        if j==1:continue
        # All signed terms follow Neural minus counterpart. Costs positive, savings negative.
        def parts(v):
            x,t1=v[j][j],v[j][1]
            t2,y=v[1][j],v[1][1]
            w=((t1-x)+(y-t2))*.5
            u=((t2-x)+(y-t1))*.5
            assert w+u==y-x
            return dict(price=w,tree=u,total=w+u,interaction=(y-t2)-(t1-x),sourceBase=t1-x,
                        sourceNetwork=y-t2,actual=v[1][5]-v[j][5],skew=w+u-v[1][5]+v[j][5])
        q=decomposition[source]={k:interval(lambda v:parts(v)[k]) for k in parts(next(iter(rows.values())))}
        q['mirror']=[]
        for i in (0,1):
            def arm(v):return {a:[v[a,b][i] for b in range(6)] for a in range(3)}
            q['mirror'].append({k:interval(lambda v:parts(arm(v))[k]) for k in ['price','tree','total','actual']})
        q['reversed']=sum(parts(v)['price']*parts(v)['tree']<0 for v in rows.values())
        q['rankDisagrees']=sum(parts(v)['total']*parts(v)['actual']<0 for v in rows.values())
        leverage=sorted((parts(v)['tree']/1000,k,parts(v)['price']/1000) for k,v in rows.items())
        q['tails']=[leverage[0],leverage[-1]]
    return dict(n=len(rows),meanUs=prices,checks=checks,neuralMinus=decomposition)
def main(dev=False):
    pin(0);guard(dev)
    raw={a:flatten(a) for a in ([t.DEVELOP] if dev else t.ORD)}
    report={k:analyze(x) for k,x in raw.items()}
    if not dev:report['both']=analyze({q:v for z in raw.values() for q,v in z.items()})
    publish('tape.json',report,dev)
    print('PASS fixed answers',[(k,y['n']) for k,y in report.items()])
if __name__=='__main__':main('trial' in sys.argv)
