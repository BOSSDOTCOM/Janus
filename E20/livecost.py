"""Whole uninstrumented searches. No learner can benefit from the counter-only clock probes."""
from free20 import *
ARMS0=['H','Hbuild','Additive','MatchedLinear','Neural','Repeat','FreshSum','Lazy','Auto']
ARMSP=[k for k in ARMS0 if k not in ['H','Auto']]
def other():
 pin(0)
 z={str(i):sha(neural(64,1,i,True)) for i in [0,2]}
 put('verification/cost-x64.json',z)
def corrected(k):return 'H' if k=='Hbuild' else k if k in OBS else 'Neural'
def clocks(a,i):return [*{k:v for k,v in go(i,a).items() if k!='T'}.items()][1:]
def gname(a,port):return 'live-'+a+('-x64' if port else '-native')
def sub(a,port):return [i for i in indices(a) if not port or i%4==0 or a==DEVELOP]
def assemble(st,k,fit,port):
 if k=='Hbuild':
    f=O/'onlyH'/('portable.exe' if port else 'native.exe')
    assert sha(f)==obj('anchor.json')['builds'][f.stem]
    return st.enter_context(Client(f))
 if k in ['FreshSum','Lazy','Auto']:
    op={'FreshSum':0,'Lazy':2,'Auto':4}[k]
    if port:
        f=O/'nn'/f'w64b1p{op}p.exe'
        assert sha(f)==obj('verification/cost-x64.json')[str(op)]
    else:f=diagnosticpath(op)
    return st.enter_context(NeuralClient(f,file(fit,'Neural')))
 return opener(st,fit,corrected(k),port)
def order(a,i,port,arms):
 seq=[]
 for k in arms:
    for key,g in clocks(a,i):seq.append([k,key,g])
 seq.append(['Repeat','positive','nodes 33000'])
 rng=random.Random(121997+101*i+sum(map(ord,a))+int(port))
 rng.shuffle(seq)
 return seq
def observe_live(U,a,i,port):
 p=position(roots(a)[i]['path'])
 # Identical model warm before a price round. No counter work until both timed passes end.
 events=[];diag={}
 seq=order(a,i,port,U)
 for j in [0,1]:
    for k,m,request in seq[::1 if not j else -1]:
        events.append([j,k,m,U[k].query(p,request)])
 # A separate copy of each search using diagnostics writes interrupted work.
 for k in sorted(U,key=lambda x:next(q for q,t in enumerate(seq) if t[0]==x)):
    U[k].set(Diagnostics='true')
    diag[k]=U[k].query(p,'movetime 20')
    U[k].set(Diagnostics='false')
 return dict(i=i,a=a,port=port,events=events,timed=diag)
def checklive(r,a,i,free,port,full=False):
 assert r['i']==i and r['a']==a and r['port']==port
 b=board(roots(a)[i]['path'])
 refs=free['arms']
 arms=ARMSP if port else ARMS0
 plan=order(a,i,port,arms)
 assert len(r['events'])==len(plan)*2
 assert [[k,m] for j,k,m,q in r['events']]==[x[:2] for x in plan+plan[::-1]]
 for j,k,m,q in r['events']:
    assert 'total' not in q and q['wall']>0
    cmp=refs[corrected(k)]
    if m!='positive':
        assert sig(q)==sig(cmp[m]),(a,i,k,m)
    else:
        prefix=sig(cmp['N'])[1]
        assert sig(q)[1][:len(prefix)]==prefix
    if full:validate(b,q)
 assert set(r['timed'])==set(arms)
 for k,z in r['timed'].items():
    assert z['total']>=z['completed'] and z['qnodes']<=z['total']
    assert z['completed']==(z['iters'][-1]['n'] if z['iters'] else 0)
    ref=refs[corrected(k)]['4']['iters']
    assert all(iteration_sig(u)==iteration_sig(v) for u,v in zip(z['iters'],ref))
    if full:validate(b,z)
def live(a,fit,port):
 idx=sub(a,port);rng=random.Random(25066+sum(map(ord,a)))
 rng.shuffle(idx)
 free=allfree(a)
 t=clock()
 with ExitStack() as st:
    U={k:assemble(st,k,fit,port) for k in (ARMSP if port else ARMS0)}
    for c in U.values():
        for path in [['e2e4'],['c2c4','c7c5'],['d2d4','g8f6']]:
            ask(c,path,'depth 4');ask(c,path,'nodes 30000')
    for j in range(0,len(idx),10):
        blocks.execute(gname(a,port),f'{j:04}',idx[j:j+10],lambda i:observe_live(U,a,i,port),lambda i,v:checklive(v,a,i,free[i],port))
        print(gname(a,port),j,round(clock()-t,2),utc(),flush=True)
def check(a,port):
 free=allfree(a)
 ix=[]
 for r in blocks.read(gname(a,port)):
    i=r['i'];checklive(r,a,i,free[i],port,True);ix.append(i)
 assert sorted(ix)==sub(a,port)
 print('PASS',gname(a,port),len(ix))
def run():
 authorized();pin(4)
 for a in ORD:
    for port in [a=='rep',a!='rep']:live(a,DEMO,port)
def trial():
 pin(0)
 for port in [False,True]:
    live(DEVELOP,'pilot0',port);check(DEVELOP,port)
if __name__=='__main__':
 for item in sys.argv[1:]:globals()[item]()
