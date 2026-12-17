"""Post-lock alternative explanation. No labels returned to learners."""
from base19 import *
from probe19 import cp
def run(live):
 hits=Counter();s=[]
 for i,z in enumerate(read19('panel.json')):
    if z['k']=='ordinary':continue
    g=read19(f'micro/{i:03}.json')
    d=g['probes']['4']['replies']
    if any(v is None or 'swing' not in v for v in d):continue
    if any(v['played']!=v['original'] for v in d):s.append((i,z['r'],d))
 if live:
    pin(2)
    with teacher() as e:
        for i,r,d in s:
            a=R/f'defenses/{i}.json'
            if a.exists():continue
            b=board(r['path'])
            root=[assess(e,b,m,180000) for m in r['moves']]
            values=[forced(e,board(r['path']+[m]),[v['played'],v['original']],[180000]) for m,v in zip(r['moves'],d)]
            save19(a,dict(root=root,labels=values))
            print(i,flush=True)
 delta=[]
 for i,r,d in s:
    record=read19(f'defenses/{i}.json');p=record['root']
    hits['cases']+=1
    diff=[];orig=[];free=[];opinions=[]
    for m,v,w in zip(r['moves'],d,record['labels']):
        a=w['180000'];f=a['forced'];u=v['played'];o=v['original'];best=a['free']['pv'][0]
        cost=f[u]['cp']-f[o]['cp'];diff.append(cost);orig.append(f[o]['cp']);free.append(f[best]['cp'])
        for name,q in f.items():
            t=board(r['path']+[m]);assert name==q['pv'][0]
            for a1 in q['pv']:t.push_uci(a1)
        if u!=o:
            hits['changes']+=1;hits['same']+=best==u;hits['atLeast12']+=cost>=12;hits['worse']+=cost<=-12
            hits['old']+=best==o;hits['tied']+=v['swing']==0
        opinions+=list(f.values())+[a['free']]
    tg=gap(p);hg=d[1]['swing']-d[0]['swing'];sg=diff[1]-diff[0]
    hits['mate']+=mate(opinions+p)
    if not mate(opinions+p) and abs(tg)>=12:
        hits['clear']+=1;hits['align']+=hg*tg>0;hits['both']+=hg*tg>0 and sg*tg>0
        hits['analystDef']+=int(tg*(free[1]-free[0])>0 and tg*(orig[1]-orig[0])<=0)
    delta.append([i,tg,hg,sg,orig[1]-orig[0],free[1]-free[0]])
 hits['calls']=sum(2+sum(1+len(a['180000']['forced']) for a in read19(f'defenses/{i}.json')['labels']) for i,_,_ in s)
 print(hits);save19('results/defenses.json',dict(count=hits,delta=delta))
if __name__=='__main__':run('live' in sys.argv)
