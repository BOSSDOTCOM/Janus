from receipts19 import *
def rates():
 m=read19('results/panelMechanism.json')
 estimates=Counter();summary=defaultdict(Counter)
 for k in ['state','placement','distinct']:
    d=m['counts'][k+'4']
    for h in ['valid','admit','defense','later']:
        estimates[h]+=m['prevalence'][k]*d.get(h,0)/d['n']/3.6
 for i,z in enumerate(read19('panel.json')):
    if z['k']=='ordinary':continue
    q=read19(f'micro/{i:03}.json')
    for policy in ['Uniform','Near','Sensitive','Axiom','Ridge']:
        v=summary[policy]
        if policy!='Uniform':v['cost']+=q['observe']['ms']
        if not choose(policy,q['observe']['x'],read19('policy.json')['model'],.5):continue
        v['n']+=1;w=m['cases'][i];v['switch']+=w['4']['change'];v['cost']+=q['probes']['4']['roots']['ms']
        if w['4']['valid']:
            v['admit']+=w['use'];v['cost']+=sum(q['analyst']['root']['12000']['forced'][u]['ms'] for u in z['r']['moves'])
 # Independent comparison at fixed evidence and fit level. Rating-scale results are separate.
 rootbills={};count=Counter();goals=defaultdict(Counter);trials=[]
 for a in read19('selection.json')['fits']:
    ev=ledger19('core',a,'Revisit')
    cells=[]
    for j,t in enumerate(ev):
        if t['event']=='debit':
            cells.append((ev[j+1]['t']-t['t'],t['debit']))
        if t['event']=='bank' and not t['probe']:count['denied']+=1
    rootbills[a]=[sum(x for x,y in cells),len(cells)*.15, max(x for x,y in cells)]
    for task in arms:
        v=ledger19('core',a,task)
        count['bytes']+=ticket('core',a,task).stat().st_size
        for e in v:
            if e['event']=='fit':
                goals[task+str(e['deadline'])].update(n=e['n'],used=e['retained'])
 for t in read19('results/survival.json')['trials']:
    if t['group']!='panel':continue
    i=t['i'];e=read19('quality/panel/%03d.json'%i)
    z=read19('map.json')[t['a']]
    if 'again' in e['q']['H']:
        for k in ['Revisit','Delete']:
            q=e['q'][z[k]];count[k+'repeatTrials']+=1;count[k+'noise']+=q['again']['move']!=q['20']['move']
 out=dict(estimates=estimates,selected=summary,count=count,bookkeeping=rootbills,checkpoints=goals)
 print(estimates,summary,count,sum(z[0] for z in rootbills.values()),sum(z[1] for z in rootbills.values()))
 save19('results/rates.json',out)
if __name__=='__main__':rates()
