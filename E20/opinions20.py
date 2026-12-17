"""One independent effort per candidate, plus unrestricted. Preserve the complete matching score trace."""
from free20 import *
from analyst import Analyst
def root_budgets(a,i):return [12000]+([120000] if i%5==0 or a=='exposed' else [])
def leaf_budgets(i):return [3072]+([24000] if i%10==0 else [])
def auditor(lines,force=None):
 assert lines[-1].startswith('bestmove ')
 m=lines[-1].split()[1]
 assert m not in ('(none)','0000') and (force is None or m==force)
 seen=0;exacts=[]
 for line in lines:
    words=line.split()
    if 'nodes' in words:seen=max(seen,int(words[words.index('nodes')+1]))
    if not {'depth','pv','score','nodes'}.issubset(words):continue
    if 'upperbound' in words or 'lowerbound' in words:continue
    pv=words[words.index('pv')+1:]
    if pv[:1]!=[m]:continue
    v=words.index('score')
    units=words[v+1];y=int(words[v+2])
    assert units in ('mate','cp')
    cp=y if units=='cp' else (1 if y>0 else -1)*(10000-abs(y))
    exacts.append(dict(cp=cp,mate=(y if units=='mate' else None),pv=pv,d=int(words[words.index('depth')+1]),n=int(words[words.index('nodes')+1])))
 return dict(best=m,answer=exacts[-1] if exacts else None,reported=seen)
def consult(e,p,n,force=None):
 # Explicit end of reset before every position, no previous-game PV or transposition state.
 t=clock()
 e.command('ucinewgame\nisready');e.receive(b'readyok')
 e.command('position '+position(p)+'\ngo nodes '+str(n)+(' searchmoves '+force if force else ''))
 lines=[v.rstrip().decode() for v in e.receive(b'bestmove ')]
 us=int(1e6*(clock()-t))
 q=auditor(lines,force)
 return dict(q,requested=n,us=us,lines=lines)
def verify_one(p,n,q,force=None):
 assert q['requested']==n and q['us']>=0
 for k,v in auditor(q['lines'],force).items():assert q[k]==v
 b=board(p);assert b.parse_uci(q['best'])
 if q['answer']:
    for m in q['answer']['pv']:b.push_uci(m)
def condensed(q):
 return {k:v for k,v in q.items() if k not in ['lines','us']}
def proposed(a,i,row):
 return set(roots(a)[i].get('moves',[]))|{x['move'] for k,m,j,x in flatfree(row)}
def paths_sample(q):
 rec=next(v for v in q['arms'] if v['d']==4)
 for who in PLAY:
    for slot,(n,cp,pv) in enumerate(rec['final'][who+'-none']['leaves']):
        if n:yield who,slot,n,cp,pv
def inputs(a):
 free=allfree(a)
 cross={q['i']:q for q in blocks.read(sets(a,0))}
 assert set(free)==set(cross)
 return free,cross
def act(e,a,i,free,cross):
 p=roots(a)[i]['path'];cand=proposed(a,i,free)
 primary=[dict(free=consult(e,p,n),n=n) for n in root_budgets(a,i)]
 cand.update(x['free']['best'] for x in primary)
 for r in primary:r['force']={m:consult(e,p,r['n'],m) for m in sorted(cand)}
 leaf=[]
 for name,s,n,cp,pv in paths_sample(cross):
    l=[consult(e,p+pv,N) for N in leaf_budgets(i)]
    leaf.append(dict(player=name,slot=s,seen=n,cp=cp,pv=pv,labels=l))
 return dict(a=a,i=i,choice=primary,leaf=leaf,analyst=e.name)
def verify_op(a,i,r,free,cross):
 p=roots(a)[i]['path']
 assert a==r['a'] and i==r['i'] and r['analyst'].startswith('id name Stockfish 19')
 cand=proposed(a,i,free)
 cand.update(q['free']['best'] for q in r['choice'])
 for n,z in zip(root_budgets(a,i),r['choice'],strict=True):
    assert z['n']==n;verify_one(p,n,z['free'])
    assert sorted(cand)==list(z['force'])
    for m,q in z['force'].items():verify_one(p,n,q,m)
 for ss,q in zip(paths_sample(cross),r['leaf'],strict=True):
    assert ss==(q['player'],q['slot'],q['seen'],q['cp'],q['pv'])
    for n,x in zip(leaf_budgets(i),q['labels'],strict=True):verify_one(p+q['pv'],n,x)
def iterall(r):
 for z in r['choice']:
    yield z['free']
    yield from z['force'].values()
 for event in r['leaf']:yield from event['labels']
def opgroup(a):return 'opinions-'+a
def collectop(a,e,lane=0,nlanes=1):
 free,cross=inputs(a);idx=indices(a)
 for p in range(lane*10,len(idx),10*nlanes):
    def fetch(i):return act(e,a,i,free[i],cross[i])
    def audit(i,z):return verify_op(a,i,z,free[i],cross[i])
    blocks.execute(opgroup(a),f'{p:04}',idx[p:p+10],fetch,audit)
    print(a,lane,p,utc(),flush=True)
def auditop(a):
 free,cross=inputs(a)
 n=Counter();ix=[]
 for r in blocks.read(opgroup(a)):
    i=r['i'];ix.append(i);verify_op(a,i,r,free[i],cross[i])
    for q in iterall(r):
        n['queries']+=1;n['us']+=q['us'];n['reported']+=q['reported'];n['requested']+=q['requested'];n['missing']+=q['answer'] is None
 assert ix==indices(a)
 print('PASS',a,n,flush=True)
 return dict(n)
def oper(j):
 pin(2*j+2)
 with Analyst(1) as e:
    for a in CROSS:collectop(a,e,j,5)
def run():
 authorized();pinned()
 with cf.ProcessPoolExecutor(5) as pool:list(pool.map(oper,range(5)))
def trial():
 pin(0);pinned()
 with Analyst(1) as e:collectop(DEVELOP,e)
 auditop(DEVELOP)
if __name__=='__main__':globals()[sys.argv[1]]()