"""Extra cross-checks. No effect on gate definitions."""
from receipts19 import *
from fixtures19 import check_reply
from infer19 import tfit
def metering():
 # unique records in primary files. A node count is actual reported nodes, includes overruns.
 counts=defaultdict(Counter)
 def walk(tag,v):
    if isinstance(v,dict):
        if {'mate','cp','pv','n','d','ms'}<=v.keys():
            counts[tag].update(calls=1,n=v['n'],ms=v['ms']);return
        for u in v.values():walk(tag,u)
    if isinstance(v,list):
        for u in v:walk(tag,u)
 for g in ['case75','case1119','cross','extremes']:walk(g,read19(g+'.json'))
 for path in ['learn','micro','quality']:
    for f in (R/path).rglob('*.json'):walk(path if path!='quality' else f.parent.name,read19(f))
 for f in (R/'physical').rglob('*.jsonl'):
    for q in lines19(f):
        if q['event']=='answer':walk(f.parent.name,q['value'])
 return counts
def audit():
 out={};ct=Counter();models=read19('models.json')|dict(H=prior)
 total=defaultdict(float)
 for a,ids in read19('map.json').items():
    rows={k:unpack('core',a,k)[0] for k in arms}
    for u,v,w in zip(*(rows[k] for k in arms)):
        ct['common']+=1
        assert clean(u['r'])==clean(v['r'])==clean(w['r'])
        if u['r']['reason']=='ok' and any(u['r']['B'][1:17]):
            assert clean(u['answers'])==clean(v['answers'])==clean(w['answers'])
            ct['ordinary']+=1
        elif w['answers']:
            assert clean(u['answers'])==clean(w['answers'])
            ct['repurchased']+=1
    rr=rows['Revisit']
    for e in rr:
        if 'extra' in e:
            total['d4']+=e['extra']['ms']
            total['teacher']+=sum(v['ms'] for v in e['answers'])
    def useful(k):return set(z['i'] for z in rows[k] if z.get('ok') and not zero(z['r']['B']))
    ct['displaced']+=len(useful('Fresh')-useful('Revisit'))
    ct['additional']+=len(useful('Revisit')-useful('Fresh'))
    priorrows={z['i']:z for z in rr if z.get('ok') and 'extra' in z}
    for group,i,trial in read19('follow/'+a+'.json'):
        if group!='in':continue
        z=priorrows[i];h=z['r']
        for name in ['Delete','Revisit']:
            m=ids[name];u=trial[m]['branch']
            if u['B']:
                assert dot(u['B'],models[m])==cp(u['old'][0]['it'])-cp(u['old'][1]['it'])
                if zero(u['B']):
                    category=state(dict(path=h['path'],old=u['old']))
                    ct[name+category]+=1
            ct[name+'sameOld']+=int([q['it']['pv'] for q in u['old']]==[q['it']['pv'] for q in h['old']])
 out.update(common=ct,acquisition=total)
 s=read19('results/strength.json')['primary'];waves=defaultdict(lambda:[[],[]]);first=Counter()
 for g in read19('results/ledger.json')['primary']:
    waves[g['fit']][g['half']//100].append(g['point'])
 out['passDifference']=tfit([stats.mean(a)-stats.mean(b) for a,b in waves.values()])
 panel=read19('panel.json');ct=Counter();d5=Counter()
 for i,z in enumerate(panel):
    q=read19(f'micro/{i:03}.json');r=z['r'];p=q['probes']
    for o,j in zip(p['3']['roots']['old'],r['old']):pathcheck(j,o)
    for d,t in p.items():
        for w in t['replies']:
            if w and 'swing' in w:check_reply(w)
    if z['k']=='ordinary':continue
    ct['zeros']+=1
    act=[]
    for d in ('4','5'):
        if d not in p:continue
        t=p[d];B=t['roots']['B']
        act.append(bool(B and any(B[1:17])))
        a,b=t['replies']
        if all(v and 'swing' in v for v in [a,b]):
            diff=a['swing']-b['swing'];ct[d+'defense12']+=abs(diff)>=12
            ct[d+'materialEither']+=max(a['swing'],b['swing'])>=12
            ct[d+'cancel']+=diff==0 and max(a['swing'],b['swing'])>0
            ct[d+'gap12']+=abs(cp(a['free'])-cp(b['free']))>=12
    if len(act)==2:d5[str(act)]+=1
    if z['k']=='state':
        x,y=q['restart']
        if x['fen'].split()[:4]==y['fen'].split()[:4]:
            ct['sameAfter3']+=1
            ct['restartDiff']+=cp(x['isolated'])!=cp(y['isolated'])
    if not q['other']:continue
    a,b=r['moves'];tab=q['analyst']['root']['12000']['forced']
    ct['other']+=1;ct['otherAgree']+=int((tab[a]['cp']-tab[b]['cp'])*(q['other'][1]['mover']-q['other'][0]['mover'])>0)
 out.update(micro=ct,transition=d5)
 out['meters']=metering()
 out['refresh']=len(read19('refresh.json'))
 print(ct,d5,out['common'],out['passDifference'],sum(v['calls'] for v in out['meters'].values()))
 save19('results/review.json',out)
if __name__=='__main__':audit()
