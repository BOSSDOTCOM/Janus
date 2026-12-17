"""Paired real engine queries and independent forced alternatives."""
from core15 import *
from contextlib import ExitStack
from features import both
import datetime
prior=[1,2,6,5,18,2,28,29,-13,-10,7,26,-3,-16,-6,-3,-1,0]
radius=[0,1,3,4,7,2,9,9,6,6,3,8,4,8,4,2,5,0]
def dot(w,x):return sum(a*b for a,b in zip(w,x))
def clip(v):return max(-26000,min(26000,v))
def facts(b,root):return [a-c for a,c in zip(*both(b,root))]
def child(b,m):
 q=b.copy();q.push_uci(m)
 return facts(q,b.turn)
def clients(stack,ms):
 z={}
 for m in ms:
    c=z[m]=stack.enter_context(Client(command(m)));activate(c,m);c.query('startpos','depth 3')
 return z
def view(b,it):
 q=b.copy()
 for u in it['pv']:q.push_uci(u)
 return facts(q,b.turn)
def pair(c,b,path):
 # Two quiet choices, as in E13. If unavailable, retain unrestricted diagnostics.
 moves=sorted(m.uci() for m in b.legal_moves if not b.is_capture(m) and not m.promotion)
 if len(moves)<2:moves=sorted(m.uci() for m in b.legal_moves)
 r=query(c,path,'depth 3 searchmoves '+' '.join(moves))
 moves.remove(r['move'])
 s=query(c,path,'depth 3 searchmoves '+' '.join(moves))
 return [r,s]
def example(c,path):
 b=board(path)
 a=pair(c,b,path)
 top=[v['iters'][-1] for v in a];moves=[v['move'] for v in a]
 if any(it['kind']!='cp' or not it['pv'] or it['pv'][0]!=u for it,u in zip(top,moves)):return dict(reason='mate',a=a)
 leaves=[view(b,it) for it in top]
 if any(clip(dot(prior,x))!=it['score'] for x,it in zip(leaves,top)):return dict(reason='nonstatic',a=a)
 raw=[child(b,m) for m in moves]
 gap=top[0]['score']-top[1]['score']
 assert gap>=0
 quiet=not b.is_check() and all(not (b.is_capture(b.parse_uci(m)) or b.parse_uci(m).promotion) for m in moves)
 def diff(z):return [u-v for u,v in zip(*z)]
 return dict(a=a,quiet=quiet,moves=moves,gap=gap,raw=raw,leaves=leaves,F=diff(raw),B=diff(leaves))
def assess(e,b,u,n):
 e.configure({'Clear Hash':None})
 t=time.perf_counter()
 v=e.analyse(b,chess.engine.Limit(nodes=n),root_moves=[chess.Move.from_uci(u)] if u else None)
 score=v['score'].relative
 pv=[m.uci() for m in v['pv']]
 assert pv and (not u or pv[0]==u)
 q=b.copy()
 for move in pv:q.push_uci(move)
 return dict(cp=score.score(mate_score=10000),mate=score.mate(),pv=pv,d=v['depth'],n=v['nodes'],ms=1000*(time.perf_counter()-t))
def forced(e,b,moves,budgets):
 z={};choices=set(moves)
 for n in budgets:
    free=assess(e,b,None,n);choices.add(free['pv'][0]);z[str(n)]=dict(free=free)
 for n in budgets:
    z[str(n)]['forced']={m:assess(e,b,m,n) for m in sorted(choices)}
 return z
def last(r):return r['iters'][-1]
def work(cl,i,path,learn=False):
 ms=['H','FR','FT','BR','BT','Flip'] if learn else ['H','K','C']
 rng=random.Random(15230+i)
 order=rng.sample(ms,len(ms))
 # Save independent complete costs at each requested depth.
 modes={'3':'depth 3','4':'depth 4'}
 if not learn:modes.update({'5':'depth 5','6':'depth 6'})
 modes.update(lo='movetime 8',hi='movetime 20',lo2='movetime 8',hi2='movetime 20',n='nodes 30000',work='movetime 20')
 q={m:{} for m in ms}
 for j,(k,lim) in enumerate(modes.items()):
    for m in order[::(-1 if (j%2 if k not in ('lo','hi','lo2','hi2') else k.endswith('2')) else 1)]:
        c=cl[m];c.set(Diagnostics=str(k in ('n','work')).lower())
        v=query(c,path,lim)
        assert v['iters'] and v['move']==last(v)['pv'][0],(path,k,v)
        q[m][k]=v
 if not learn and i%8==0:
    for k in ['4','n']:
        cl['D'].set(Diagnostics=str(k=='n').lower())
        check=query(cl['D'],path,modes[k])
        assert sig(check)==sig(q['H'][k])
        q.setdefault('D',{})[k]=check
 return q
def verifyline(c,b,path,m,d=3):
 a=query(c,path,'depth '+str(d)+' searchmoves '+m)
 assert a['move']==m
 return a
def scan(arm,idx,n,learn=False):
 ms=['H','FR','FT','BR','BT','Flip'] if learn else ['H','K','C','D']
 with ExitStack() as s,teacher() as e:
    cl=clients(s,ms)
    data=sample(arm)
    for i in range(idx,n,5):
        f=f'scan/{arm}/{i:03}.json'
        if (here/f).exists():continue
        path=data[i]['moves'];b=board(path)
        t0=time.perf_counter()
        q=work(cl,i,path,learn)
        moves={v['move'] for z in q.values() for v in z.values()}
        other={}
        if learn:
            x=example(cl['H'],path)
            moves.update(y['move'] for y in x['a'])
            other['pair']=x
            other['forced']={m:[verifyline(cl[m],b,path,y['move']) for y in x['a']] for m in ['BT','FT','BR','FR','H']}
        t1=time.perf_counter()
        labs=forced(e,b,moves,[15000,60000] if not learn else [60000])
        put(f,dict(game=data[i]['game'],q=q,labels=labs,ordinary=t1-t0,analyst=time.perf_counter()-t1,**other))
        if i%25==0:print(arm,i,flush=True)
def parallel(args):
 t=time.perf_counter()
 ps=[sp.Popen([sys.executable,'-B',*args,str(i)]) for i in range(5)]
 rc=[p.wait() for p in ps]
 print(args,'wall seconds',round(time.perf_counter()-t,2),flush=True)
 assert rc==[0]*5,rc
if __name__=='__main__':
 if sys.argv[1]=='lane':
    a,n,i=sys.argv[2:];pin(int(i)*2+2);scan(a,int(i),int(n),a.startswith('l'))
 else:
    for pair0 in sys.argv[1:]:
        a,n=pair0.split(':');parallel([__file__,'lane',a,n])
