"""Post-trial training-only early warning analysis and crosswalk to measured decisions."""
from analysis import *
import csv
rows=list(csv.DictReader(open('watch.csv')))
hard={x['game']:x for x in read('train4') if x['method']=='1'}
plain={x['game']:x for x in read('train4') if x['method']=='0'}
base={x['game']:x for x in rows if x['threshold']=='0'}
assert len(base)==1024 and len(rows)==4096
for g,r in base.items():assert all(r[k]==hard[g][f] for k,f in [('value','value'),('root','key'),('n','n')])
res=[]
for th in (1,8,64):
    alarms=[]
    for x in rows:
        if int(x['threshold'])!=th:continue
        g=x['game'];b=base[g];anchor=int(plain[g]['n'])
        if x['alarm']=='0':
            assert b['n']==x['n']
            continue
        local=int(b['subtree'])-int(x['subtree'])
        total=int(b['n'])-int(x['n'])
        alarms.append(dict(game=g,threshold=th,rank=int(x['initialRank']),alpha=x['alpha'],beta=x['beta'],siblings=x['afterChildren'],spent=int(x['spent']),
                severity=int(severe(anchor,int(b['n']))),firstGain=local,totalGain=total,after=total-local,remaining=int(b['subtree'])-int(x['spent'])-1))
    log('signals',threshold=th,sites=sum(int(x['ply'])>=0 for x in base.values()),alarms=len(alarms),
        **{k:sum(x[k] for x in alarms) for k in ['severity','spent','remaining','firstGain','after','totalGain']},
        overshoot=max(x['spent']-th for x in alarms),median=st.median(x['spent'] for x in alarms),
        wins=sum(x['totalGain']>0 for x in alarms),hurt=sum(x['totalGain']<0 for x in alarms),
        changes=sum(x['after']!=0 for x in alarms),perfect=sum(max(0,x['totalGain']) for x in alarms))
    tables['warning'].extend(alarms)
save()
print(tables['signals'])
