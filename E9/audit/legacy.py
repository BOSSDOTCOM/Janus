"""Historical sample only. Join game identities before any aggregate."""
import csv,statistics as st
from pathlib import Path
from math import ceil
assert __debug__
src=Path(__file__).resolve().parents[2]/'E8'
for arm in ['test','replica']:
    ids=[x.split('|')[1] for x in (src/f'data/{arm}.txt').read_text().splitlines()][:192]
    assert len(set(ids))==192
    def take(label,mode):
        found={}
        for row in csv.DictReader((src/f'raw/{arm}{label}.csv').open(newline='')):
            if row['game'] in ids and row['method']==str(mode):
                g=row['game']
                assert g not in found
                assert row['d']=='4' and row['eval']=='0' and int(row['pvs'])==(label=='pvs')
                rec={k:int(row[k]) for k in ['n','q','ev','value','edges','again','scouts','raises','redo','key']}
                assert rec['n']==rec['edges']+rec['again']+3
                found[g]=rec
        assert found.keys()==set(ids)
        return [found[g] for g in ids]
    deltas=[]
    for mode in (0,15):
        a,b=take('4',mode),take('pvs',mode)
        assert all(x['value']==y['value'] for x,y in zip(a,b))
        sums=lambda rec,k:sum(z[k] for z in rec)
        delta=[y['n']-x['n'] for x,y in zip(a,b)]
        deltas.append(delta)
        plus=[x for x in delta if x>0]
        ratio=100*sum(delta)/sums(a,'n')
        print(arm,'plain' if not mode else 'guard',sums(a,'n'),sums(b,'n'),'delta visits %',round(ratio,5),'net',sum(delta),'q',sums(b,'q')-sums(a,'q'),'eval',sums(b,'ev')-sums(a,'ev'))
        print('more/equal, median delta, positive mass, max, top5% positive share',len(plus),delta.count(0),st.median(delta),sum(plus),max(plus),round(sum(sorted(plus,reverse=True)[:ceil(.05*len(ids))])/sum(plus),4))
        print('narrow, raises, retries, inclusive retry count',*[sums(b,k) for k in ['scouts','raises','again','redo']])
        print('min/max dPct dropping one',*[round(f(100*(sum(delta)-v)/(sums(a,'n')-r['n']) for v,r in zip(delta,a)),4) for f in [min,max]])
    diff=[y-x for x,y in zip(*deltas)]
    print('interaction aggregate, median, >0, top 3, min after deleting one',sum(diff),st.median(diff),sum(x>0 for x in diff),sorted(zip(diff,ids),reverse=True)[:3],sum(diff)-max(diff))
