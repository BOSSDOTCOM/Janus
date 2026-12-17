"""Unrestricted predictions. Each deployment sees each root, with all moves including third choices."""
from cross20 import *
DEVELOP='choice'
FITS_ALL=runs()
OBS=PLAY+['MatchedLinear']
def go(i,a):
 return {**{str(d):'depth '+str(d) for d in depths(i,a,0)},'N':'nodes 30000','T':'movetime 20'}
def group(a):return 'free-'+a
def roster(a):
 primary='pilot0' if a==DEVELOP else DEMO
 return {**{k:(primary,k) for k in OBS},**{f+'/'+k:(f,k) for f in FITS_ALL[1:] for k in ('Neural','Additive') if a in ORD}}
def attempts(i,key):return 3 if i%8==0 and key in PLAY else 1
def iteration_sig(v):return [v[k] for k in ['d','kind','score','n','pv']]
def ascp(row):
 if row['kind']=='cp':return row['score']
 u=row['score']
 return (-1 if u<0 else 1)*(30000-len(row['pv']))
def checksrun(b,r,mode,verbose):
 if verbose:validate(b,r)
 if mode=='T':
    assert not 'total' in r and r['wall']>=0
 else:
    assert r['completed']<=r['total'] and r['qnodes']<=r['total'] and r['evals']<=r['total']
    assert r['completed']==(r['iters'][-1]['n'] if r['iters'] else 0)
    if mode=='N':assert r['total']==30000 or r['depth']==48 or not r['iters'][-1]['pv']
    else:assert r['depth']==int(mode) and r['completed']==r['total']
 for i,z in enumerate(r['iters'],1):
    assert z['d']==i and z['kind'] in ['cp','mate']
def checkfree(a,i,r,verbose=False):
 assert r['a']==a and r['i']==i
 p=roots(a)[i]['path'];b=board(p)
 f=r['arms']
 assert set(f)==set(roster(a))
 assert sorted(r['order'])==sorted([[k,m,j] for k in f for m in go(i,a) for j in range(attempts(i,k) if m=='T' else 1)])
 for name,u in f.items():
    assert set(u)==set(go(i,a))
    assert len(u['T'])==attempts(i,name)
    known={}
    for mode,z in u.items():
        for entry in (z if mode=='T' else [z]):
            checksrun(b,entry,mode,verbose)
            assert b.parse_uci(entry['move'])
            for it in entry['iters']:
                v=iteration_sig(it)
                assert known.setdefault(it['d'],v)==v,(i,a,name,mode,it)
def getfree(a,i,eng):
 p=roots(a)[i]['path']
 out={n:{'T':[]} for n in eng}
 keys=list(eng)
 schedule=[]
 rng=random.Random(781203+101*i+sum(map(ord,a)))
 # All timed requests run without diagnostics. A setting is changed only before the next mode.
 modes=['T','d'];rng.shuffle(modes)
 for m in modes:
    rng.shuffle(keys)
    for k in keys:eng[k].set(Diagnostics='false' if m=='T' else 'true')
    if m=='T':
        for j in range(max(attempts(i,k) for k in keys)):
            for k in keys[::1 if j!=1 else -1]:
                if j<attempts(i,k):
                    schedule.append([k,'T',j])
                    out[k]['T'].append(eng[k].query(position(p),go(i,a)['T']))
    else:
        jobs=[(k,u) for k in keys for u in go(i,a) if u!='T']
        rng.shuffle(jobs)
        for k,u in jobs:
            schedule.append([k,u,0])
            out[k][u]=eng[k].query(position(p),go(i,a)[u])
 return dict(i=i,a=a,arms=out,order=schedule)
def indices(a):
 n=len(roots(a))
 if a==DEVELOP:return [0,1,4,5,6,8,10,15]
 return list(range(n))
def gatherfree(a):
 t=clock()
 with ExitStack() as st:
    U={k:opener(st,*v) for k,v in roster(a).items()}
    for k,c in U.items():
        for p in [['e2e4'],['d2d4','d7d5']]:ask(c,p,'depth 4')
    idx=indices(a)
    random.Random(8526+sum(map(ord,a))).shuffle(idx)
    for j in range(0,len(idx),10):
        blocks.execute(group(a),f'{j:04}',idx[j:j+10],lambda i:getfree(a,i,U),lambda i,v:checkfree(a,i,v))
        print('free',a,j,round(clock()-t,2),utc(),flush=True)
def flatfree(q):
 for k,d in q['arms'].items():
    for m,r in d.items():
        if m=='T':
            for j,x in enumerate(r):yield k,m,j,x
        else:yield k,m,0,r
def allfree(a):
 z={v['i']:v for v in blocks.read(group(a))}
 assert len(z)==len(indices(a)) and set(z)==set(indices(a))
 return z
def deepfree(a,repeat=False):
 z=allfree(a)
 n=0;det=0
 with ExitStack() as st:
    if repeat:U={k:opener(st,*v,stats_on=True) for k,v in roster(a).items()}
    for i,q in z.items():
        p=roots(a)[i]['path']
        checkfree(a,i,q,True)
        for k,m,j,r in flatfree(q):
            n+=1
            if m!='T':
                det+=1
                if repeat:
                    v=U[k].query(position(p),go(i,a)[m])
                    assert sig(r)==sig(v) and all(r[g]==v[g] for g in ('total','completed','evals','probes','hits','replay','retries','qnodes'))
 print('PASS',group(a),n,det,'fixed',flush=True)
 return {'requests':n,'fixed':det}
def run():
 authorized();pin(4)
 for a in CROSS:gatherfree(a)
def trial():
 pin(0)
 gatherfree(DEVELOP)
 deepfree(DEVELOP,True)
if __name__=='__main__':globals()[sys.argv[1]]()