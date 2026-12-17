"""Registered warm-source, fixed number of teacher questions with a physical cost ceiling.
Every row of all stages gets a stable id. An unreceipted file always stops the pipeline.
"""
from validation import *
from traincheck import floats
from formats import model
def contract():return obj('contract.json')
def runs():return ['f%02d'%i for i in range(contract()['fits'])]
def timediff(t,u):return (dt.datetime.fromisoformat(u)-dt.datetime.fromisoformat(t)).total_seconds()
def affordable(used,limit):
 assert math.isfinite(used) and 0<=used<=limit,('time contract',used,limit)
def checked(lockname='design'):
 # No computed timing can substitute for an independently frozen program.
 z=obj('lock-'+lockname+'.json')
 for k,h in z['entries'].items():assert sha(R/k)==h,k
 return sha(R/('lock-'+lockname+'.json'))
def learner(a,k):
 plan=contract()
 m=plan[k]
 name=m['name']
 seed=int(plan['seeds'][a]) if k=='Neural' else 0
 return name,seed,m['setting'],m['steps']
def out(a,k):return R/'fits'/a/k
def verify_fit(a,k):
 d=out(a,k)
 q=obj(d/'done.json')
 name,seed,rate,steps=learner(a,k)
 assert [q[i] for i in ['a','name','seed','rate','steps']]==[a,name,seed,rate,steps]
 assert q['design']==sha(R/'lock-design.json')
 assert q['sha']==sha(d/'model.jn') and q['float']==sha(d/'reference.bin')
 assert model(d/'model.jn').id==q['id']
 assert q['input']==obj('derived/'+a+'.json')['hashes']['train']
 assert q['examples']==obj('derived/'+a+'.json')['derived']['accepted']
 assert q['trainers']==obj('contract.json')['trainers']
 assert q['begin']<=q['exported']<=q['end']
 assert abs(timediff(q['begin'],q['end'])-q['fitSeconds'])<1.
 if k!='MatchedLinear':
    used=cost(a)['common']+q['fitSeconds']
    affordable(used,contract()['limit'])
    assert q['debit']==used
 return q
def shared():
 # As if each contender required the entire common unscored index.
 return sum(x['seconds'] for x in obj('data/months.json'))+obj('data/reservoir.json')['seconds']+obj('checks/reserved.json')['reservation']+contract()['indexReserve']
def cost(a):
 q=obj(f'fits/{a}/derivation.json')
 receipts=[obj(f'charges/{a}-{i}.json') for i in range(5)]
 ready=sum(r['seconds'] for r in receipts)
 assert sum(x['questions'] for x in receipts)==contract()['queries']
 src=shared()
 # Sum the paid segments separately so an interrupted run is still fully charged.
 label=q['collection']['seconds']
 acquisition=max(ready,label)
 return dict(index=src,collection=acquisition,observedLane=ready,billedBlocks=label,
        prepared=q['elapsed'],common=src+acquisition+q['elapsed'])
def collectlane(j):
 cpu=2+j*2;pin(cpu)
 c=contract();n=c['queries']
 for a in runs():
    rec=R/f'charges/{a}-{j}.json'
    if rec.exists():
        q=obj(rec)
        assert q['cpu']==cpu and all(sha(R/'paid'/a/d/'done.json')==x for d,x in q['done'].items())
        continue
    t=clock();start=utc()
    it=iter(paths(a));i=0;inputs=0;charged=0;skipped=0;seen={}
    while b:=list(itertools.islice(it,BATCH)):
        if i%5==j:
            items=list(map(position,b));label='%04d'%i;f=chunk(a)/label/'done.json'
            prior=f.exists()
            z=block(cpu,chunk(a),i,items,c['effort'],Analyst)
            seen[label]=sha(f);inputs+=len(items);charged+=z['seconds']
            if prior:skipped+=z['seconds']
            elif len(z['segments'])>1:skipped+=sum(v['seconds'] for v in z['segments'][:-1])
            if not prior:
                print(utc(),a,i,cpu,len(items),round(z['seconds'],2),flush=True)
        i+=1
    assert len(seen)==n//(5*BATCH) and inputs==n//5
    used=clock()-t+skipped
    assert used>=charged-.1
    put(rec,dict(seconds=used,preResume=skipped,cpu=cpu,worker=os.getpid(),utc=start,finish=utc(),questions=inputs,done=seen))
    print('lane',utc(),a,j,round(used,2),flush=True)
def buy():
 print('start',utc(),os.getpid(),checked(),flush=True)
 pinned()
 with cf.ProcessPoolExecutor(5) as pool:
    f=[pool.submit(collectlane,i) for i in range(5)]
    for x in f:x.result()
 print('finished',utc(),flush=True)
def data(a):
 t=clock();start=utc()
 d=R/'fits'/a/'derivation.json'
 if d.exists() and (O/(a+'.train')).exists():
    assert sha(O/(a+'.train'))==obj('derived/'+a+'.json')['hashes']['train']
    return
 x=verify(a)
 q,u=prepare(a)
 assert q['count']==x['totals'] and q['acquire']==x['seconds']
 if not d.exists():
    put(d,dict(start=start,collection=x,seconds=u,elapsed=clock()-t,end=utc()))
def check_tools():
 for i,h in contract()['trainers'].items():assert sha(O/i)==h
def train(a,k,offline=False):
 name,seed,setting,steps=learner(a,k)
 f=out(a,k)
 if not offline and (f/'done.json').exists():return verify_fit(a,k)
 if not offline:assert not f.exists(),('incomplete fit, preserve and reconcile',f)
 prefix=O/'training'/a/k/'run'
 check_tools()
 receipt=cost(a)
 if not offline and k!='MatchedLinear':affordable(receipt['common']+contract()['headroom'],contract()['limit'])
 # Pure training-stream monitoring. Validation never controls optimization.
 source=O/(a+'.train')
 t=clock();start=utc()
 marker=O/'training'/a/(k+'-monitor.bin')
 marker.parent.mkdir(exist_ok=True,parents=True)
 with source.open('rb') as src:marker.write_bytes(src.read(8192*104))
 obs,m,v=runfit(a,name,seed,setting,steps,prefix,source=source,valid=marker)
 exported=utc()
 assert obs['examples']==obj('derived/'+a+'.json')['derived']['accepted']
 assert obs['id']==model(m).id
 res=dict(obs,monitor=sha(marker),input=sha(source),trainers=contract()['trainers'],design=sha(R/'lock-design.json'))
 if name.startswith('N'):
    state=prefix.with_suffix('.e'+str(steps))
    res['state']=sha(state)
    assert state.stat().st_size==12+12*((768*(1 if families[name][1]==1 else 5)+3)*families[name][0]+1)
 if offline:
    old=verify_fit(a,k)
    for key in res:
        if key=='seconds':continue
        if key=='records' and name.startswith('N'):
            def strip(r):return [{k:v for k,v in x.items() if k not in ('seconds','opt_s')} for x in r]
            assert strip(old[key])==strip(res[key])
        else:assert old[key]==res[key],(a,k,key)
    return old
 put(f/'model.jn',m.read_bytes());put(f/'reference.bin',v.read_bytes())
 if name.startswith('N'):put(f/'adam.z',zlib.compress(state.read_bytes(),1))
 assert sha(f/'model.jn')==res['sha'] and sha(f/'reference.bin')==res['float']
 stop=utc()
 elapsed=clock()-t
 debit=elapsed+receipt['common']
 if k!='MatchedLinear':affordable(debit,contract()['limit'])
 res.update(fitSeconds=elapsed,begin=start,exported=exported,end=stop,debit=debit)
 put(f/'done.json',res)
 return verify_fit(a,k)
def kinds():
 keys=['Neural','Additive']
 if contract()['MatchedLinear']['name']!=contract()['Additive']['name']:keys.append('MatchedLinear')
 return keys
def task(j):
 pin(2+2*j)
 for i,a in enumerate(runs()):
    if i%5!=j:continue
    data(a)
    for k in kinds()[::1 if i%2==0 else -1]:
        r=train(a,k);print(utc(),a,k,r['examples'],round(r['fitSeconds'],2),round(r['debit'],1),r['sha'][:12],flush=True)
def fit():
 print(utc(),'start',checked(),flush=True)
 check_tools()
 with cf.ProcessPoolExecutor(5) as pool:list(pool.map(task,range(5)))
 print('finished',utc(),flush=True)
if __name__=='__main__':globals()[sys.argv[1]]()
