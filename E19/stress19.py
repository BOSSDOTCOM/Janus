"""Post-lock challenges. Do not replace registered results."""
from infer19 import *
def main():
 clocks=read19('results/clocks.json');ledger=read19('results/ledger.json');s=read19('results/strength.json')
 book=read19('entrants.json')
 counts=Counter();flagged=set();out={};classes=Counter()
 for name,d in clocks.items():
    for m in read19('results/'+name+'.json')['messages']:
        assert re.search(r'Timeouts: \d+|Crashed: 0',m),m
    groups=defaultdict(list)
    for f,i,j,x in d['out']:groups[f,i,j%2].append([j,x])
    for (f,i,c),items in groups.items():
        p=Path(f)
        meta=read19(p.parent.parent/'run.json');z=meta['order'][int(p.parent.name[1:])+i//2]
        flagged.add((name,z))
        raw=(R/f).read_text().split('[Event ')[i+1];tags=re.findall(r'\{(.*?)\}',raw)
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
    half=({24:2.06865761042}[n])*max(z['sd'],z['risk']['noise'])/n**.5
    mu=z['ci'][0]
    out[k]=dict(flagged=bad,dropped=infer(X),lose=infer(Y),win=infer(Z),floor=[mu-half,mu+half])
 out['residuals']=[[k,n,v] for (k,n),v in sorted(counts.items())]
 out['classes']=classes
 save19('results/stress.json',out)
 print(out)
if __name__=='__main__':main()
