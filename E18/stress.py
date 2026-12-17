"""Post-lock challenges. Do not replace registered results."""
from infer import *
def main():
 clocks=rd('results/clocks.json');ledger=rd('results/ledger.json');s=rd('results/strength.json')
 book=rd('entrants.json')
 counts=Counter();flagged=set();out={};classes=Counter()
 for name,d in clocks.items():
    for m in rd('results/'+name+'.json')['messages']:
        assert re.search(r'Timeouts: \d+|Crashed: 0',m),m
    groups=defaultdict(list)
    for f,i,j,x in d['out']:groups[f,i,j%2].append([j,x])
    for (f,i,c),items in groups.items():
        p=Path(f)
        meta=rd(p.parent.parent/'run.json');z=meta['order'][int(p.parent.name[1:])+i//2]
        flagged.add((name,z))
        raw=(root18/f).read_text().split('[Event ')[i+1];tags=re.findall(r'\{(.*?)\}',raw)
        side=re.search(r'^\['+('Black' if c else 'White')+r' "(.*?)"\]',raw,re.M)[1]
        cat='forfeit' if 'loses on time' in raw else 'zero info' if any(tags[j].startswith('/0') for j,x in items) else 'other'
        classes[cat+' '+side]+=1
        counts[(cat,sum(t[1] for t in items))]+=1
 for k,v in ledger.items():
    z=s[k];n=len(z['fits']);X=defaultdict(list);Y=defaultdict(list);Z=defaultdict(list)
    bad=0
    for g,h in zip(v[::2],v[1::2]):
        a=g['fit'];q=(g['point']+h['point'])/2
        anomaly=(g['wave'],g['index']) in flagged or any('time' in x['reason'].lower() for x in (g,h))
        bad+=anomaly
        if not anomaly:X[a].append(q)
        Y[a].append(0 if anomaly else q);Z[a].append(1 if anomaly else q)
    def infer(arr):return tfit([mean(row) for row in arr.values()])
    # Rule out unrealistically tight conclusions when 4 fit means accidentally coincide.
    half=({4:3.182446305,16:2.13144954556}[n])*max(z['sd'],z['risk']['noise'])/n**.5
    mu=z['ci'][0]
    out[k]=dict(flagged=bad,dropped=infer(X),lose=infer(Y),win=infer(Z),floor=[mu-half,mu+half])
 z=s['fastMinusSlow'];order=[book['w%03d'%i]['fit'] for i in range(8)]
 out['clockOrder']=[mean(v for f,v in zip(s['bridge']['fits'],z['scores']) if (f in order)==first) for first in [True,False]]
 out['residuals']=[[k,n,v] for (k,n),v in sorted(counts.items())]
 out['classes']=classes
 # Matched recheck: only compare analyst budgets on identical audited positions.
 idx=rd('map.json')
 for a in ['test','repeat']:
    shift=[];change=0
    for i in range(0,len(book18(a)),6):
        r=rd(f'probe/{a}/{i:03}.json')
        def loss(t,n):
            m=r['q'][t]['20']['move'];v=r['labels'][str(n)]['forced']
            return min(300,max(x['cp'] for x in v.values())-v[m]['cp'])
        change+=r['labels']['60000']['free']['pv'][0]!=r['labels']['180000']['free']['pv'][0]
        shift.append([[mean(loss(t.get(k,k),n) for t in idx.values()) for k in ('H','Shallow60','Stable60')] for n in [60000,180000]])
    out[a]=dict(freeChanged=change,n=len(shift),byEffort=[[mean(x[j][k] for x in shift) for k in range(3)] for j in range(2)])
 print(classes,out['residuals'],flush=True)
 print(out['parent'],out['screen'],out['deep15'],flush=True)
 write18('results/stress.json',out)
if __name__=='__main__':main()
