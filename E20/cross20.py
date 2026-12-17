"""Controlled advice study, outside play. No exchange except a verified first move."""
from contexts import *
from panel20 import roots,authorized,ORD
import blocks20 as blocks
CROSS=ORD+['panel','exposed']
FITS=['f%02d'%j for j in range(0,24,4)]
def depths(i,a,slot):
 if slot:return [4]
 return [3,4]+([5] if i%5==0 or a=='exposed' else [])
def compare(v,t):
 return (v['n'],v['pv'],v['score'])==(t['n'],t['pv'],t['score'])
def measurement(engines,p,d,seed,again=False,allmoves=False,leaves=False):
 rng=random.Random(seed)
 move={};raw={};control={};cost=[]
 ordering=['H','Neural'];rng.shuffle(ordering)
 repeats=2 if again else 1
 for name in ordering:
    q=engines[name].search(p,d-1)
    raw[name]=[q]
    move[name]=q['pv'][0]
 advice={'none':'-',**move}
 order=[(name,hint) for name in ADVICE for hint in advice]
 rng.shuffle(order)
 if leaves:order.append(('Additive','none'))
 sample={}
 # Timer inside the executable. A counter pass follows all timing and never donates state.
 for turn in range(repeats):
    for name,hint in order[::1 if turn==0 else -1]:
        if turn and name=='Additive':continue
        q=engines[name].search(p,d,advice[hint])
        key=name+'-'+hint
        sample.setdefault(key,[]).append(q)
        cost.append([key,q['ns']])
    if turn==0 and repeats==2:
        for name in ordering[::-1]:
            q=engines[name].search(p,d-1);assert compare(q,raw[name][0])
            raw[name].append(q)
 for name,hint in order:
    key=name+'-'+hint
    q=engines[name].search(p,d,advice[hint],inspect=True,seed=seed if leaves and hint=='none' else 0)
    assert all(compare(q,s) for s in sample[key]),(p,key,sample[key],q)
    if not (leaves and hint=='none'):del q['leaves']
    q.pop('ns');control[key]=q
 b=board(p)
 forced={}
 for name in ADVICE:
    x=engines[name]
    cand={*move.values()}
    for hint in advice:
        z=control[name+'-'+hint]
        cand.add(z['pv'][0]);cand.add(z['first'])
    if allmoves:cand={m.uci() for m in b.legal_moves}
    forced[name]={}
    for u in sorted(cand):
        v=x.search(p,d,only=u)
        forced[name][u]=[v['score'],v['pv'],v['n']]
 return dict(d=d,advice=raw,sourceOrder=ordering,cost=cost,final=control,forced=forced,enumerated=allmoves)
def verify(p,v,view=None,deep=False):
 b=board(p)
 d=v['d']
 for name in ADVICE:
    free=v['final'][name+'-none'];score0=free['score']
    f=v['forced'][name]
    if v['enumerated']:assert set(f)=={m.uci() for m in b.legal_moves}
    assert max(q[0] for q in f.values())==score0
    for hint in ['none',*ADVICE]:
        z=v['final'][name+'-'+hint]
        assert z['score']==score0 and z['pv'] and f[z['pv'][0]][0]==score0,(p,d,name,hint,score0,z)
        if hint!='none':assert z['first']==v['advice'][hint][0]['pv'][0]
        assert z['first'] in f
        if deep:
            end=evaluate_endpoint(b,z['pv'],view)
            assert end['score'][name]==score0,(p,d,name,z,end)
    for c in v['advice'][name]:
        assert c['pv'][0] in f and b.parse_uci(c['pv'][0])
 if 'Additive-none' in v['final']:
    for who in PLAY:
        u=v['final'][who+'-none']
        assert sum(x[0] for x in u['leaves'])==u['evals']
        if deep:assert evaluate_endpoint(b,u['pv'],view)['score'][who]==u['score']
        for i,(n,cp,trail) in enumerate(u['leaves']):
            if n:
                assert (len(trail)==d if not i else d<len(trail)<d+4 if i==1 else len(trail)==d+4)
                if deep:
                    leaf=board(p+trail)
                    assert cp==view.score(who,leaf)
def sets(a,slot):
 return f"advice-{a}-{slot}"
def clients(s,fit,slot):
 return {k:s.enter_context(One(fit,k)) for k in (PLAY if not slot else ADVICE)}
def warm(C):
 for c in C.values():
    for p in [['e2e4'],['d2d4','d7d5']]:
        c.search(p,4);c.search(p,3,inspect=True)
def gather(a,slot,fit,dev=False):
 with ExitStack() as s:
    z=roots(a);U=clients(s,fit,slot);warm(U)
    idx=list(range(len(z)))
    if dev:idx=[0,1,4,5,6,8,10,15]
    rng=random.Random(1708+31*slot+sum(map(ord,a)))
    rng.shuffle(idx)
    group=sets(a,slot)
    def action(i):
        p=z[i]['path']
        runs=[]
        for d in depths(i,a,slot):
            runs.append(measurement(U,p,d,241092+11*i+d+5191*slot,again=i%4==0,allmoves=d==3 and i<4 and a in [*ORD,'choice'],leaves=not slot and d==4))
        return dict(i=i,a=a,fit=fit,arms=runs)
    def validate(i,q):
        assert i==q['i'] and q['fit']==fit and [v['d'] for v in q['arms']]==depths(i,a,slot)
        for v in q['arms']:verify(z[i]['path'],v)
    for j in range(0,len(idx),20):blocks.execute(group,f'{j:04d}',idx[j:j+20],action,validate)
    print(group,len(idx),utc(),flush=True)
def run():
 pin(4);authorized()
 for slot,f in enumerate(FITS):
    for a in (CROSS if not slot else ORD):gather(a,slot,f)
def check(a,slot,fit,dev=False,redo=False):
 group=sets(a,slot);z=roots(a)
 view=View(fit)
 count=0;events=0;values=0;duplicates=set()
 with ExitStack() as s:
    if redo:U=clients(s,fit,slot)
    for q in blocks.read(group):
        i=q['i'];p=z[i]['path']
        assert i not in duplicates and q['fit']==fit;duplicates.add(i)
        for v in q['arms']:
            verify(p,v,view,True)
            events+=sum(u['evals'] for u in v['final'].values());count+=1
            values+=sum(len(f) for f in v['forced'].values())
            if redo:
                w=measurement(U,p,v['d'],241092+11*i+v['d']+5191*slot,allmoves=v['enumerated'],leaves='Additive-none' in v['final'])
                assert w['forced']==v['forced'] and w['final']==v['final']
                for name in ADVICE:assert compare(v['advice'][name][0],w['advice'][name][0])
 assert len(duplicates)==(8 if dev else len(z))
 print('PASS',group,count,events,values,flush=True)
 return dict(cases=count,evals=events,forced=values)
def trial():
 pin(0)
 gather('choice',0,'pilot0',True)
 check('choice',0,'pilot0',True,True)
if __name__=='__main__':globals()[sys.argv[1]]()
