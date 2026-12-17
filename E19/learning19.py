from buy19 import *
from infer19 import tfit,mean
def fixed():
 times=read19('fixed.json');pairs=[a-b for a,b in times.values()]
 result=dict(saving=tfit(pairs),fraction=sum(pairs)/sum(q[0] for q in times.values()),blocks=pairs)
 # Common pilot rows. Additional fixed-work rows measured separately in the same units.
 base0=[];pool=[];paid=0;ct=0
 for i in range(12):
    a='p%02d'%i
    for z in unpack('fixed',a,'Shallow')[0]:
        if i<6:
            if z.get('ok') and not zero(z['B']):base0.append(z)
        else:pool.append(z)
        if 'B' in z and zero(z['B']):
            paid+=sum(t['ms'] for t in z['answers']);ct+=1
 dev=sorted([z for j in range(4) for z in read19('learn/%d.json'%j)['rows'] if 'observe' in z],key=lambda t:t['i'])
 rng=random.Random(1940);permutation=rng.sample(dev,len(dev));model=read19('policy.json')['model']
 result.update(zero=ct,labelMs=paid,common=len(base0),w=collect.fit(base0))
 budget=ct*26/2;strategies={}
 for k in ['Ordinary','Uniform','Shuffled','Axiom','Ridge','Near','Sensitive']:
    ms=0;rows=[];ask=0;seen=0
    for z in (pool if k=='Ordinary' else permutation if k=='Shuffled' else dev):
        if ms>=budget:break
        seen+=1
        if k=='Ordinary':
            ms+=z['r']['ms']+sum(t['ms'] for t in z['answers'])
            if z.get('ok'):rows.append(z)
            continue
        if k not in ('Uniform','Shuffled'):
            ms+=z['observe']['ms']
            if not decide(k,z['observe']['x'],model):continue
        ms+=z['d']['ms'];ask+=1
        if 'lab' in z:
            ms+=sum(t['ms'] for t in z['lab'])
            ok,y=target('Shallow',z['lab'],None)
            if ok:rows.append(dict(B=z['d']['B'],target=y,ok=True))
    if ms>budget and rows: # explicit overshoot, report actual spend
        pass
    w=collect.fit(base0+rows)
    strategies[k]=dict(n=len(rows),seen=seen,extensions=ask,ms=ms,w=w,changes=sum(x!=y for x,y in zip(result['w'],w)))
 result.update(budget=budget,strategies=strategies)
 save19('fixedAnalysis.json',result);print(result['saving'],result['fraction'],paid,ct,flush=True)
def logsummary(task):
 data=read19(task+'checks.json')
 out={}
 for key in (arms if task=='core' else policies):
    rows=[u for a,u in data.items() if a.endswith(key)]
    seq=[v['check'][-1] for v in rows]
    agg=Counter()
    for v in seq:agg.update(v['count'])
    out[key]=dict(count=agg,fields={f:sum(v[f] for v in seq) for f in ['saved','fit','charged','balance','screen']},peak=max(v['peak'] for v in seq))
 if task=='core':
    fs=read19('selection.json')['fits'];names=read19('map.json')
    for k,l in [('Fresh','Shallow'),('Revisit','Fresh'),('Revisit','Shallow')]:
        diff={}
        for v in ['all','active','admit','pairs']:
            diff[v]=tfit([data[a+k]['check'][-1]['count'][v]-data[a+l]['check'][-1]['count'][v] for a in fs])
        diff['changed']=sum(names[a][k]!=names[a][l] for a in fs)
        out[k+l]=diff
    out['deleteChanged']=sum(names[a]['Delete']!=names[a]['Revisit'] for a in fs)
    bill=[]
    for a in fs:
        paid=set();s=0.
        for e in ledger19('core',a,'Shallow'):
            if e['event']=='screen' and e['r']['reason']=='ok' and zero(e['r']['B']):paid.add(e['i'])
            if e['event']=='answer' and e['i'] in paid:s+=e['price']
        bill.append(s)
    out['teacher']=tfit(bill)
 save19(task+'summary.json',out)
if __name__=='__main__':
 for task in sys.argv[1:]:
    if task=='fixed':fixed()
    else:logsummary(task)
