"""Research-only access to closed player identities, the H reference, and prefix histories."""
from entrants20 import *
from formats import both,rows,LinearModel
from inspect20 import singles_path
PLAY=['H','Additive','Neural']
ADVICE=['H','Neural']
DEMO='f00'
def pair(name):
 a,k=name.split('/')
 assert k in [*kinds(),'H']
 return a,k
def file(a,k):
 if k=='H':return None
 if a.startswith('pilot'):return picked(a,contract()[k]['name'])
 return out(a,k)/'model.jn'
def opener(stack,a,k,portable=False,stats_on=False):
 if k=='H':
    c=anchor(stack) if not portable else stack.enter_context(Client(O/'onlyH/portable.exe'))
 else:c=stack.enter_context(NeuralClient(binary(k,portable),file(a,k)))
 if stats_on:c.set(Diagnostics='true')
 return c
class Classical:
 def __init__(self):
    self.w=(1,2,6,5,18,2,28,29,-13,-10,7,26,-3,-16,-6,-3,-1,0)
    self.id='H'
 def run(self,b):
    h,g=both(b,b.turn)
    return max(-26000,min(26000,sum(w*(a-q) for w,a,q in zip(self.w,h,g,strict=True)))),None
class View:
 def __init__(self,a=DEMO):
    self.fit=a
    self.cache={'H':Classical()}
    for k in kinds():self.cache[k]=model(file(a,k))
 def all(self,b):
    return {k:m.run(b)[0] for k,m in self.cache.items()}
 def score(self,k,b):return self.cache[k].run(b)[0]
def evaluate_endpoint(b,pv,view):
 # Exact consequence under a fixed legal line with negotiated draw semantics.
 c=b.copy()
 for m in pv:c.push_uci(m)
 sign=(-1)**len(pv)
 tag='static'
 if c.is_checkmate():raw={k:len(pv)-30000 for k in view.cache};tag='mate'
 elif c.is_stalemate() or c.is_insufficient_material() or c.halfmove_clock>=100 or c.is_repetition(3):
    raw={k:0 for k in view.cache};tag='draw'
 else:raw=view.all(c)
 return dict(fen=c.fen(),turn='w' if c.turn else 'b',tag=tag,check=c.is_check(),score={k:sign*v for k,v in raw.items()})
def available(a,k):
 if k=='H':return 'H'
 return contract()[k]['name']
class One:
 """Direct diagnostics. Each response constructed by a new full-window worker."""
 def __init__(self,a,k):
    key=available(a,k);e=singles_path(key)
    assert sha(e)==obj('verification/binaries.json')['single-'+key]
    opt=[];tag='H'
    if k!='H':
        m=file(a,k)
        tag=model(m).id
        opt=[m,tag]
    self.p=sp.Popen([e,*opt],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
    hello=self.p.stdout.readline().strip().split()
    assert hello[0]==tag
    self.sizes=list(map(int,hello[1:]))
    self.tag=tag
 def __enter__(self):return self
 def __exit__(self,*exc):
    self.p.stdin.close();assert self.p.wait(timeout=20)==0
 def search(self,path,d,advice='-',only='-',q=4,inspect=False,seed=0):
    data=[str(int(inspect)),str(seed),str(d),str(q),advice,only,*path]
    self.p.stdin.write(' '.join(data)+'\n');self.p.stdin.flush()
    line=self.p.stdout.readline()
    assert line,(path,d,advice,only)
    v=json.loads(line)
    if inspect:
        assert sum(t[0] for t in v['leaves'])==v['evals']
        if advice!='-':assert v['first']==advice
    if only!='-':assert v['pv'][0]==only
    return v
def singlecheck():
 pin(0)
 # Only development cases, include exposed fixtures.
 records0=[]
 with ExitStack() as x:
    who='pilot0'
    view=View(who)
    X={k:x.enter_context(One(who,k)) for k in PLAY}
    U={k:opener(x,who,k) for k in PLAY}
    histories=[obj('../E19/case'+i+'.json')['screen']['path'] for i in ['75','1119']]+list(paths('choice'))[:20]
    for p in histories:
        b=board(p)
        for k in PLAY:
            for depth in [3,4]:
                v=X[k].search(p,depth)
                a=X[k].search(p,depth,inspect=True,seed=91)
                assert [v[y] for y in ('score','n','pv')]==[a[y] for y in ('score','n','pv')]
                assert a['score']==evaluate_endpoint(b,a['pv'],view)['score'][k]
                ref=ask(U[k],p,f'depth {depth}')['iters'][-1]
                if ref['kind']=='cp':assert a['score']==ref['score']
                hinted=X[k].search(p,depth,ref['pv'][0],inspect=True)
                forced=X[k].search(p,depth,only=ref['pv'][0])
                assert a['score']==hinted['score']==forced['score']
                records0.append([k,p,depth,a['n'],a['score'],a['pv'],a['first'],ref['pv'],hinted['n']])
 put('verification/single-dev.json',records0)
 print('PASS',len(records0),'single vs UCI and counters')
if __name__=='__main__':singlecheck()
