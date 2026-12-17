from quality19 import *
from panel19 import recovered
from infer19 import mean,tfit
def uncertainty(v):
 # rows are independent roots, columns paired retrained fits. Two marginal intervals + conservative sum.
 raw=list(map(mean,v));fit=list(map(mean,zip(*v)))
 m=mean(raw);d=2.1*stats.stdev(raw)/len(raw)**.5
 return dict(mean=m,root=[m-d,m+d],fit=tfit(fit)[1:],stress=[m-d+tfit(fit)[1]-m,m+d+tfit(fit)[2]-m])
def diagnostics(a):
 ids=read19('map.json');kinds=arms+['Delete','H'];out={}
 v=observations(a);book=roots(a)
 for z,r in zip(v,book):
    assert z['game']==r['game']
    b=board(r['moves'])
    for m,w in z['q'].items():
        for q in w.values():validate(b,q)
    for t,l in z['labels'].items():
        assert {q['move'] for w in z['q'].values() for q in w.values()}|{l['free']['pv'][0]}<=set(l['forced'])
        for m,w in l['forced'].items():
            assert w['pv'][0]==m
            j=b.copy()
            for u in w['pv']:j.push_uci(u)
 for mode,n in [('20',60000),('3',60000),('again',60000),('20',180000)]:
    group=[z for z in v if str(n) in z['labels'] and mode in z['q']['H']]
    panel={}
    for m in kinds:
        cells=[]
        for z in group:
            row=[]
            for idx in ids.values():
                q=z['q'][idx.get(m,m)][mode];move=q['move'];p=z['q'][idx.get(m,m)]['20']
                a1=loss(z,move,n)
                assert a1==min(300,max(x['cp']-z['labels'][str(n)]['forced'][move]['cp'] for x in z['labels'][str(n)]['forced'].values()))
                row.append([move,a1,int(a1>=100),p['move']!=move,last(q)['d'] if q['iters'] else 0,q['wall']])
            cells.append(row)
        panel[m]=cells
    res={}
    for m,M in panel.items():
        flat=sum(M,[]);n0=len(flat)
        res[m]=dict(mean=mean(u[1] for u in flat),severe=mean(u[2] for u in flat),noise=mean(u[3] for u in flat),depth=mean(u[4] for u in flat),wall=mean(u[5] for u in flat),tail=mean(sorted(u[1] for u in flat)[-max(1,n0//10):]))
    for m,k in [('Revisit','Fresh'),('Revisit','Delete'),('Fresh','Shallow')]:
        pairs=[list(zip(u,w)) for u,w in zip(panel[m],panel[k])]
        flat=sum(pairs,[]);n0=len(flat)
        res[m+k]=dict(n=len(group),changed=sum(u[0]!=w[0] for u,w in flat),pairs=n0,better=sum(u[1]<w[1] for u,w in flat),worse=sum(u[1]>w[1] for u,w in flat),
         rescue=sum(u[2]<w[2] for u,w in flat),damage=sum(u[2]>w[2] for u,w in flat),
         loss=uncertainty([[u[1]-w[1] for u,w in r] for r in pairs]),severe=uncertainty([[u[2]-w[2] for u,w in r] for r in pairs]))
    out[mode+'_'+str(n)]=res
 save19('results/'+a+'.json',out)
def effect(t):
 v=t['roots']['old'];re=t['replies']
 if any(not q or 'swing' not in q or 'retain' not in q or cp(q['retain'])==None for q in re):return 'unresolved'
 own=sum((1-2*j)*(cp(q['later'])-cp(q['retain'])) for j,q in enumerate(re))
 defense=re[0]['swing']-re[1]['swing'];continuation=cp(re[0]['retain'])-cp(re[1]['retain'])
 assert cp(v[0]['it'])-cp(v[1]['it'])==own-defense+continuation
 if defense:return 'defense'
 if own:return 'later'
 if continuation:return 'continuation'
 if any(q['played']!=q['original'] for q in re):return 'switch without net effect'
 return 'same or offset'
def micro():
 v=[z for j in range(5) for z in read19('survey/%d.json'%j)]
 n=Counter(z['k'] for z in v);summary=defaultdict(Counter);cases=[]
 for i,z in enumerate(read19('panel.json')):
    r=z['r'];k=z['k'];q=read19(f'micro/{i:03}.json')
    assert z['r']==next(u['r'] for u in v if u['i']==z['i'])
    assert r['B']==q['probes']['3']['roots']['B']
    a,b=r['moves']
    def label(t):
        w=q['analyst']['root'][str(t)]['forced'];return [w[x] for x in [a,b]]
    lo=label(12000);ok=target('Shallow',lo,None)[0];high=label(180000) if z['fifth'] else None
    cell=dict(i=i,k=k,cheap=gap(lo),use=ok,high=gap(high) if high else None)
    for d,w in q['probes'].items():
        c=summary[k+d];c['n']+=1
        changed=any(v and v['played']!=v['original'] for v in w['replies'])
        c['switched']+=changed
        B=w['roots']['B'];valid=bool(B and not zero(B))
        c['valid']+=valid;c['static']+=B!=None;c['admit']+=valid and ok
        c['selected']+=q['selected']
        c['agreement']+=int(bool(ok and B and dot(B,prior)*gap(lo)>0))
        c['tie']+=int(bool(valid and not dot(B,prior)))
        c[effect(w)]+=1
        if high and valid and ok:
            c['checked']+=1;c['persistent']+=int(gap(high)*gap(lo)>0 and target('Shallow',high,None)[0])
        cell[d]=dict(valid=valid,change=changed,why=effect(w),score=dot(B,prior) if B else None)
    if high:
        stats0=summary['effort'];stats0['n']+=1;stats0['use']+=ok;stats0['same']+=int(ok and gap(high)*gap(lo)>0)
        stats0['stable']+=int(ok and gap(high)*gap(lo)>0 and target('Shallow',high,None)[0])
        if q['other']:
            stats0['vice']+=1;stats0['viceAgrees']+=int((q['other'][1]['mover']-q['other'][0]['mover'])*gap(high)>0)
    cases.append(cell)
 save19('results/panelMechanism.json',dict(prevalence=n,screenMs=sum(z['r']['ms'] for z in v),counts=summary,cases=cases))
def survival():
 idx=read19('map.json');rates=defaultdict(Counter);trials=[];panel=read19('panel.json');obs=observations('panel')
 for a,t in idx.items():
    data={z['i']:z for z in recovered(a)}
    for group,i,trial in read19('follow/'+a+'.json'):
        if group=='in':r=data[i]['r'];y=data[i]['target']
        else:
            r=panel[i]['r'];g=read19(f'micro/{i:03}.json');L=g['analyst']['root']['12000']['forced']
            ok,y=target('Shallow',[L[u] for u in r['moves']],None)
            if not ok:continue
            if panel[i]['k']=='ordinary':group='ordinary'
            elif not (g['probes']['4']['roots']['B'] and not zero(g['probes']['4']['roots']['B'])):group='still'
        best=r['moves'][int(y<0)];other=next(u for u in r['moves'] if u!=best)
        c=rates[group];c['n']+=1
        tag=dict(group=group,i=i,a=a,best=best,other=other)
        for label in ['Delete','Revisit']:
            m=t[label];w=trial[m];B=w['branch']['B']
            x,v=w['branch']['old']
            val=((cp(x['it'])-cp(v['it']))*(1 if y>0 else -1)) if cp(x['it'])!=None and cp(v['it'])!=None else None
            free=w['free']['pv'][0]
            live=(w['live'] if group=='in' else obs[i]['q'][m]['20'])['move']
            c[label+'Collapse']+=int(bool(B and zero(B)))
            c[label+'Strict']+=int(val!=None and val>0)
            c[label+'Free']+=int(free==best);c[label+'Third']+=int(live not in r['moves'])
            c[label+'Live']+=int(live==best)
            tag[label]=[val,free,live]
        for j,s in [(0,'Strict'),(1,'Free'),(2,'Live')]:
            v=[(q[j]==best if j else q[j]!=None and q[j]>0) for q in [tag['Revisit'],tag['Delete']]]
            c['gain'+s]+=v[0]>v[1];c['harm'+s]+=v[0]<v[1]
        trials.append(tag)
 save19('results/survival.json',dict(count=rates,trials=trials))
if __name__=='__main__':
 for a in ['test','repeat','panel']:diagnostics(a);print(a,flush=True)
 micro();survival()
