from ask import *
from make16 import build,partials
policy=load('strict-policy.json')
simple=policy['simple']
rules='Margin Instability Ridge Axiom Uniform Shuffle Low High'.split()
def action(a,k):return load('actions/'+a+k+'.json')
def buy(a):
 pin(2)
 data=data16(a);w=partial(a)
 order=random.Random(1661+ord(a)).sample(rules,len(rules))
 for k in order:
    f='actions/'+a+k+'.json'
    if (loc/f).exists():continue
    cap=len(data)*2*policy['unit']*dict(Low=.10,High=.50).get(k,.25)
    with ExitStack() as s:
        start=time.perf_counter()
        c=client('mid'+a,s);startup=time.perf_counter()-start
        result=spend(data,w,k,policy,lambda r,i:branch(c,r['path'],r['moves'][i],w),cap)
    save(f,dict(**result,startup=startup,elapsed=time.perf_counter()-start))
    print(a,k,cap,result['spent'],len(result['trace']),flush=True)
 for sham in [True,False]:
    if not (loc/('actions/'+a+('Sham' if sham else 'Full')+'.json')).exists():complete(a,sham)
def screenbill(a,n):
 t=allrows(a)
 # First n lane-interleaved slots, including local rejects along each prefix.
 ends={i:max(j for j,r in enumerate(t) if r.get('slot',n)<n and r['slot']%5==i) for i in range(5)}
 # Source index must be recovered from filenames for unequal-length lanes.
 q=[r for r,p,j in zip(t,sorted((loc/'lessons'/a).glob('*.json')),range(len(t))) if j<=ends[int(p.stem)%5]]
 assert len([r for r in q if 'slot' in r])==n
 return [len(q),sum(r['ms'] for r in q),sum(r.get('labelms',0) for r in q)]
def economic(a):
 data=data16(a);w=partial(a)
 ms=next(v[3] for v in load('built/abc.json')['items'] if v[0]=='mid'+a)
 basebill=screenbill(a,1000);unit=sum(basebill[1:])/1000
 def timed(fn):
    t=time.perf_counter();v=fn()
    return v,(time.perf_counter()-t)*1000
 init,part=timed(lambda:fit(data,steps=3));assert w==init
 z,frozen=timed(lambda:fit(data))
 results=dict(Frozen=dict(w=z,ms=frozen))
 for k in ['Full','Sham']+rules:
    o=action(a,k)
    x,t=timed(lambda:fit(replaced(data,o),initial=w,steps=7))
    results[k]=dict(w=x,ms=part+t,queries=o['spent'],startup=o['startup']*1000,compile=0 if k=='Sham' else ms)
 assert z==results['Sham']['w']
 q=results['Full'];savings=sum(q[k] for k in ['ms','queries','startup','compile'])-frozen
 more=min(40,int(savings/unit))
 rows=rows16(a)
 wm,fm=timed(lambda:fit(rows[:1000+more]))
 expanded=screenbill(a,1000+more)
 results['More']=dict(w=wm,ms=fm,extra=sum(expanded[1:])-sum(basebill[1:]))
 for pair in ['Q','B']:
    for mode in ['F','B']:
        subset=[(r if pair=='Q' else r['broad']) for r in rows[:250] if r['ok'] and r['broad'].get('ok')]
        y,mt=timed(lambda:fit(subset,mode));results[pair+mode]=dict(w=y,ms=mt)
 print(a,'more',more,'common',len(subset),'vectors',len(set(tuple(v['w']) for v in results.values())))
 save('training/'+a+'.json',dict(results=results,bill=basebill,reserve=screenbill(a,1040),expanded=expanded,more=more,savings=savings,partial=part))
def cross():
 models={};pool={tuple(prior):'H'};idx={}
 for a in 'abc':
    idx[a]={}
    for k,v in load('training/'+a+'.json')['results'].items():
        key=tuple(v['w'])
        if key not in pool:
            pool[key]=a+k;models[a+k]=v['w']
        idx[a][k]=pool[key]
 save('models.json',models);save('map.json',idx);print('models',len(models))
if __name__=='__main__':
 for a in sys.argv[1:]:
    if a=='cross':cross()
    else:
        buy(a)
        if not (loc/'training'/(a+'.json')).exists():economic(a)
