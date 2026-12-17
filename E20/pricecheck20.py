"""Exploratory second calculation of execution prices and sensitivity to A/A variation.

Read the raw timed events. Do not ask the machine to reproduce the latency.
Indices are within recorded groups, times ms for UCI, ns for the two replays.
"""
from util20 import *
import zlib
def records(tag):
    seen=set()
    for file in sorted((R/'measure'/tag).glob('*/data.z')):
        r=json.loads(file.with_name('receipt.json').read_bytes())
        blob=file.read_bytes()
        assert hashlib.sha256(blob).hexdigest()==r['sha']
        for k,l in zip(r['keys'],zlib.decompress(blob).splitlines(),strict=True):
            a=json.loads(l)
            x=a['result']
            assert x['i']==a['id']==k and k not in seen
            seen.add(k)
            yield file.parent.name,x
    assert seen
def rel(x,y):
    return 1-math.fsum(x)/math.fsum(y)
def close(x,y):
    assert math.isclose(x,y,abs_tol=1.e-9,rel_tol=1.e-9),(x,y)
def signature(q):
    return (q['move'],[(x['d'],x['n'],x['kind'],x['score'],x['pv']) for x in q['iters']])
def live(arch,part,written):
    N='Neural';A='Repeat'
    data=defaultdict(list)
    for block,row in records('live-'+part+'-'+arch):
        timeline=row['events']
        h=len(timeline)//2
        for (j,k,q,x),(l,u,t,y) in zip(timeline[:h],timeline[h:][::-1],strict=True):
            assert j==0 and l==1 and k==u and t==q
            assert signature(x)==signature(y)
        for step in [0,1]:
            j=timeline[step*h:(step+1)*h]
            for run in ['4','5','N']:
                a={k:(i,z) for i,(_,k,r,z) in enumerate(j) if run==r}
                if not a:continue
                for k in ('FreshSum','Lazy','Repeat','Auto'):
                    if k in a:assert signature(a[N][1])==signature(a[k][1])
                if arch=='native':assert signature(a['H'][1])==signature(a['Hbuild'][1])
                m={k:q['wall'] for k,(i,q) in a.items()}
                if run=='N':m['extra']=next(q['wall'] for _,_,tag,q in j if tag=='positive')
                data[run].append((block,row['i'],step,a[N][0]<a[A][0],m))
    out={}
    for run in ['4','5','N']:
        g=data[run]
        prior=written['whole']['whole'][run]
        assert len(g)==2*prior['n']
        def ratio(g,a=N,b=A):
            return rel((r[-1][a] for r in g),(r[-1][b] for r in g))
        def collect(g):
            return {k:math.fsum(r[-1][k] for r in g) for k in g[0][-1]}
        orig=collect(g)
        byblock=defaultdict(list)
        for z in g:byblock[z[0]].append(z)
        blocks=[ratio(v) for v in byblock.values()]
        def center(g):return math.fsum(z[-1][N]-z[-1][A] for z in g)/len(g)
        r=dict(means={k:v/len(g) for k,v in orig.items()},alias=ratio(g),neuralFirst=ratio([z for z in g if z[-2]]),
               repeatFirst=ratio([z for z in g if not z[-2]]),period=[ratio([z for z in g if z[2]==j]) for j in [0,1]],
               gap=center(g),block=blocks,slower=sum(x<0 for x in blocks),sensitivity={})
        close(r['alias'],prior['comparison']['Neural/Repeat']['pooled']['mean'])
        w=[max(z[-1][N],z[-1][A]) for z in g]
        v=[min(z[-1][N],z[-1][A]) for z in g]
        for k,c in orig.items():
            if k in [A,N,'extra']:continue
            close(ratio(g,N,k),prior['comparison']['Neural/'+k]['pooled']['mean'])
            r['sensitivity'][k]=[1-math.fsum(w)/c,1-math.fsum(v)/c]
        if run=='N':r['work']=ratio(g,'extra',A)
        out[run]=r
    return out
def paths(arch,part,written):
    events=Counter();ns=Counter();hits=Counter()
    for block,row in records('path-'+part+'-'+arch):
        events['reads']+=row['evals'];events['edges']+=row['changes']
        for f,calls,delayed,total in row['thinned']:
            hits[f]+=calls
        for f,p,t,s in row['raw']:
            ns[f,p]+=t/(row['passes']*2)
    close(events['reads'],written['prices']['events']['evals'])
    close(events['edges'],written['prices']['events']['changes'])
    out={'events':dict(events),'cross':{},'ms':{}}
    def gap(f,k):return ns[f,k]-ns[f,3]
    for f in sorted(hits):
        out['ms'][str(f)]=[hits[f]/events['edges'],*[ns[f,k]/1.e6 for k in [2,3,4]]]
        close(1-ns[f,2]/ns[f,3],written['prices']['thin'][str(f)]['eagerGain']['mean'])
    for k in [2,4]:
        # Retain adjacent sign switches. A straight segment is an assumption.
        turns=[]
        h=sorted(hits)
        for l,r in zip(h,h[1:]):
            if gap(r,k)*gap(l,k)<=0:
                a=hits[l]/events['edges'];b=hits[r]/events['edges']
                turns.append([a,b,a+(b-a)*gap(l,k)/(gap(l,k)-gap(r,k))])
        out['cross'][str(k)]=turns
    return out
def tape(part,written):
    values={0:[],2:[]}
    for block,row in records('tape-'+part):
        prices={}
        for x in row['origins']:
            a=defaultdict(list)
            for k,t in x['prices']:a[k].append(t)
            assert set(a)==set(range(6)) and all(len(r)==2 for r in a.values())
            prices[x['key']]=a
        for base,v in values.items():
            # Compare each origin under fixed traversal, keeping the actual paired calls.
            def delta(fn,u):
                p=prices[u]
                return math.fsum(fn(n,r)-j for n,r,j in zip(p[1],p[4],p[base]))/2
            def price(fn):
                return (delta(fn,base)+delta(fn,1))/2.e3
            v.append((price(lambda n,r:n),price(lambda n,r:r),price(max),price(min)))
    out={}
    for k,name in [(0,'H'),(2,'Additive')]:
        z=values[k]
        assert len(z)==written['n']
        p=list(map(stats.fmean,zip(*z)))
        close(p[0],written['neuralMinus'][name]['price'][0])
        out[name]=dict(terms=p,slowerEvenWithFastest=sum(x[-1]>0 for x in z),
                       cheaperEvenWithSlowest=sum(x[-2]<0 for x in z))
    return out
def main():
    pin(0)
    assert (R/'lock-evidence.json').exists()
    cpu=obj('results/cpu.json')
    cost=obj('results/tape.json')
    data={}
    for a in ('test','rep'):
        q=data[a]={'tape':tape(a,cost[a])}
        for arch in ('native','x64'):
            w=cpu[arch][a]
            q[arch]=dict(live=live(arch,a,w),paths=paths(arch,a,w))
            e=q[arch]['live']['4']
            print(a,arch,'D4 blocks original slower',e['slower'],'/',len(e['block']),'worst v refresh',e['sensitivity']['FreshSum'][0])
    put('results/process.json',data)
    print('PASS raw timing audit',sha(R/'results/process.json'))
if __name__=='__main__':main()
