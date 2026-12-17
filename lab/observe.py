"""UCI black-box probes. Count full moves from completed info only."""
from match import *
import queue,threading,ctypes
from time import perf_counter_ns as now
exe=root/'release/Janus-0.1/janus-native.exe'
def pin(cpu):
 if not ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1),ctypes.c_size_t(1<<cpu)):raise ctypes.WinError()
class Client:
 def __init__(self,file=exe):
    self.p=p=sp.Popen([file],cwd=root/'out',stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1)
    q=self.q=queue.Queue()
    def read():
        for s in p.stdout:q.put(s.strip())
        q.put(None)
    threading.Thread(target=read,daemon=True).start()
    self.send('uci');assert 'id name Janus 0.1' in self.until('uciok')
    self.ready()
 def __enter__(self):return self
 def __exit__(self,*args):
    if self.p.poll()==None:
        self.send('quit')
        try:self.p.wait(3)
        except sp.TimeoutExpired:self.p.kill();raise
    assert self.p.returncode==0
 def send(self,s):
    self.p.stdin.write(s+'\n');self.p.stdin.flush()
 def until(self,key):
    buf=[]
    while True:
        t=self.q.get(timeout=12)
        assert t!=None,'EOF'
        buf.append(t)
        if t.startswith(key):return buf
 def ready(self):
    self.send('isready')
    return self.until('readyok')
 def set(self,**opts):
    for k,v in opts.items():self.send(f'setoption name {k} value {v}')
    assert self.ready()==['readyok']
 def query(self,pos,go):
    self.send('position '+pos)
    assert self.ready()==['readyok']
    t=now()
    self.send('go '+go)
    rows=self.until('bestmove')
    r=dict(wall=(now()-t)/1e6,move=rows[-1].split()[1],iters=[])
    for line in rows[:-1]:
        v=line.split()
        if line.startswith('info depth'):
            r['iters'].append(dict(d=int(v[2]),score=int(v[5]),kind=v[4],n=int(v[7]),ms=int(v[9]),pv=v[13:] if 'pv' in v else []))
        elif line.startswith('info string report'):
            r.update({k:int(x) for k,x in zip(v[3::2],v[4::2])})
        elif line.startswith('info string fallback_us'):r['fallback']=int(v[-1])
        else:raise AssertionError(line)
    return r
def validate(b,r):
 assert (b.is_legal(chess.Move.from_uci(r['move'])) if any(b.legal_moves) else r['move']=='0000'),r
 for line in r['iters']:
    z=b.copy()
    for m in line['pv']:z.push_uci(m)
    if line['kind']=='mate':assert z.is_checkmate()
 if r['iters'] and r['iters'][-1]['pv']:assert r['move']==r['iters'][-1]['pv'][0]
def sample(i):
 entry=json.load(open(root/'E12/openings.json'))['records_selected'][i]
 return 'startpos moves '+' '.join(entry['moves']),chess.Board(entry['fen'])
if __name__=='__main__':
 pin(4)
 with Client() as c:
    c.set(Diagnostics='true')
    for i in range(4):print(c.query(sample(i)[0],'depth 5'))
