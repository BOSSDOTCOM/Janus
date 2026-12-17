"""Fresh one-thread UCI questions. No imported evaluator, training data or hidden hash carry."""
from util20 import *
from contextlib import contextmanager
class Analyst:
 def __init__(self,size=1):
    self.p=sp.Popen([S],stdin=sp.PIPE,stdout=sp.PIPE,bufsize=32768)
    self.command('uci')
    self.name=next((v for v in self.receive(b'uciok') if v.startswith(b'id name ')),b'').decode().strip()
    assert self.name.startswith('id name Stockfish 19'),self.name
    self.command('setoption name Threads value 1\nsetoption name Hash value '+str(size)+'\nisready')
    self.receive(b'readyok')
 def __enter__(self):return self
 def __exit__(self,*args):
    self.command('quit');assert self.p.wait(timeout=15)==0
 def command(self,s):
    self.p.stdin.write((s+'\n').encode('ascii'));self.p.stdin.flush()
 def receive(self,end):
    lines=[]
    while True:
        s=self.p.stdout.readline()
        if not s or b'CRITICAL ERROR' in s:raise RuntimeError(lines[-1:]+[s])
        if s.startswith(end):return lines+[s]
        lines.append(s)
 def answer(self,pos,n,force=None):
    self.command('ucinewgame\nposition '+pos+'\ngo nodes '+str(n)+(' searchmoves '+force if force else ''))
    a=self.receive(b'bestmove ')
    best=a[-1].split()[1].decode()
    for v in a[-2::-1]:
        if b' score ' not in v or b' pv ' not in v or b'bound ' in v:continue
        f=v.split()
        if f[f.index(b'pv')+1].decode()!=best:continue
        k=f.index(b'score')
        units=f[k+1].decode();raw=int(f[k+2])
        assert units in ('cp','mate') and (force is None or force==best)
        return dict(cp=raw if units=='cp' else (10000-abs(raw))*(1 if raw>0 else -1),mate=raw if units=='mate' else None,d=int(f[f.index(b'depth')+1]),n=int(f[f.index(b'nodes')+1]),pv=[s.decode() for s in f[f.index(b'pv')+1:]])
    # An interrupted aspiration search may put a new move first with only a bound.
    if force is None and best not in ('0000','(none)'):
        n0=next(int(u[u.index(b'nodes')+1]) for u in (l.split() for l in a[-2::-1]) if b'nodes' in u)
        return dict(cp=32767,mate=None,d=0,n=n0,pv=[best])
    raise ValueError((pos,a[-3:]))
def sample():
 pinned()
 pin(10)
 obs=[]
 paths=[v['moves'] for v in obj('../E19/books/dev.json')['records_selected'][:160]]
 for size in (1,16):
    with Analyst(size) as e:
        for n in (1024,2500,5000):
            r=[];t=clock()
            for p in paths:r.append(e.answer(position(p),n))
            sec=clock()-t
            print(size,n,round(sec,3),round(stats.mean(z['d'] for z in r),1),round(stats.mean(z['n'] for z in r)),flush=True)
            obs.append(dict(hash=size,effort=n,seconds=sec,z=r))
 put('smoke/effort.json',obs)
if __name__=='__main__':sample()
