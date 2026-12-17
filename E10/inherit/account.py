"""Aggregate whole-root and post-site effects. Inputs and labels remain separate."""
from pathlib import Path
from collections import defaultdict,Counter
from itertools import permutations
from statistics import median
import csv,os
assert __debug__
os.chdir(Path(__file__).resolve().parent)
def rows(path):
    with path.open() as f:yield from csv.DictReader(f)
def write(name,records):
    with Path(name+'.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
def groups(arm,d):
    m=defaultdict(dict)
    for r in rows(Path('traces',arm+str(d)+'.csv')):
        k=int(r['rule']),int(r['mask'])
        g=m[r['game']]
        assert k not in g
        g[k]=r
    assert len(m)==(24 if d==6 else 128)
    return m
def labels(arm,d,m):
    output=[]
    channels='move killers quiet table return'.split()
    for ident,g in m.items():
        h=g[0,0];n=int(h['n'])
        assert all(r['score']==h['score'] for r in g.values())
        if not int(h['eligible']):
            assert len(g)==4
            continue
        donor=g[0,-1]
        after=g[0,31]
        pre='game eligible start p d a b lo hi path'.split()
        assert all(all(r[k]==donor[k] for k in pre+'extra bound exact line'.split()) for (_,mask),r in g.items() if mask)
        record=dict(arm=arm,depth=d)
        record.update((k,donor[k]) for k in pre)
        a,b,lo,hi,p,dep,price,value=[int(donor[x]) for x in 'a b lo hi p d extra bound'.split()]
        assert p+dep==d and dep>=2 and lo<=hi and a<b and price>0
        assert (hi<=a and value<=a) or (lo>=b and value>=b)
        rn=int(donor['n'])
        net=rn-n
        assert rn-int(after['n'])==price and after['pv']==donor['pv']
        later=net-price
        record.update(high=int(lo>=b),hit=n,recompute=rn,extra=price,later=later,saving=net,legacyChanged=int(later!=0))
        if later:
            # Mask 32 replays a path with the selection callback active yet no bit transferred.
            assert len(g)==37 and g[0,32]['pv']==h['pv'] and int(g[0,32]['n'])==n
            vals={i:int(g[0,i]['n']) for i in range(32)}
            effects=Counter()
            for perm in permutations(range(5)):
                w=0
                for j in perm:
                    nxt=w|(1<<j)
                    effects[j]+=vals[nxt]-vals[w]
                    w=nxt
            assert sum(effects.values())==120*later
            for j,k in enumerate(channels):record[k+'120']=effects[j]
            record.update(quietBoth=vals[6]-n,allOrder=vals[7]-n,allMemory=vals[15]-n)
        else:
            assert len(g)==6
            for k in channels:record[k+'120']=''
            record.update(quietBoth='',allOrder='',allMemory='')
        output.append(record)
    return output
def count(arm,d,m,out):
    changed=[r for r in out if r['legacyChanged']]
    losses=[r for r in out if r['saving']<0]
    wins=[r for r in out if r['saving']>0]
    def total(k):return sum(r[k] for r in out)
    print(arm,d,'roots',len(m),'eligible visits',sum(int(g[0,0]['eligible']) for g in m.values()),'sites',len(out),'later',len(changed),
          'benefit',len(wins),'harm',len(losses),'conseq',sum(r['saving']<=-1000 for r in out),
          'price',total('extra'),'later',total('later'),'net',total('saving'),'harm visits',sum(r['saving'] for r in losses))
    print('sides',Counter((r['high'],r['saving']<0) for r in out),'depth',Counter(r['d'] for r in out),
          'worst',min((r['saving'],r['game']) for r in out),'median local',median(r['extra'] for r in out))
    for k in ['move120','killers120','quiet120','table120','return120']:
        vals=[r[k] for r in changed]
        print(k,round(sum(vals)/120,2),round(sum(map(abs,vals))/120,2),sum(v!=0 for v in vals))
def proxies(arm,d,m):
    result=[]
    base=[int(g[0,0]['n']) for g in m.values()]
    for i in range(4):
        vec=[g[i,0] for g in m.values()]
        prices=[int(z['n']) for z in vec]
        save=[x-y for x,y in zip(base,prices)]
        if i==1:assert all(z['upper']=='0' for z in vec)
        if i==2:assert all(z['lower']=='0' for z in vec)
        result.append(dict(arm=arm,depth=d,rule=i,roots=len(vec),visits=sum(prices),saving=sum(save),
                    pct=round(100*sum(save)/sum(base),4),best=max(save),worst=min(save),wins=sum(v>0 for v in save),
                    losses=sum(v<0 for v in save),lower=sum(int(z['lower']) for z in vec),upper=sum(int(z['upper']) for z in vec)))
    return result
if __name__=='__main__':
    all_labels=[];all_proxies=[]
    for d in [4,5,6]:
        for arm in ['test','replica']:
            m=groups(arm,d)
            out=labels(arm,d,m)
            all_labels+=out
            count(arm,d,m,out)
            all_proxies+=proxies(arm,d,m)
    write('labels',all_labels)
    write('proxies',all_proxies)
