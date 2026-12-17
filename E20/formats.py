"""Reference view. No C++ data conversion or chess functions."""
from util20 import *
import struct
from features import both
def structrow(b,cp):
 fs=both(b,b.turn)
 h=[a-c for a,c in zip(*fs)]
 items=sorted((0 if v.color else 384)+(v.piece_type-1)*64+s for s,v in b.piece_map().items())
 return struct.pack('<32Hhh4B16h',*items,*([0]*(32-len(items))),cp,h[0],len(items),int(not b.turn),b.king(1),b.king(0),*h[1:17])
def group(s,B):
 return 0 if B==1 else (3 if s//8>1 else (0 if s%8<=2 else 1 if s%8<=4 else 2))
def rows(b,B):
 for c in (chess.WHITE,chess.BLACK):
    tr=0 if c else 56
    bucket=0 if B==1 else group(b.king(c)^tr,B)
    yield sorted(768*bucket+64*((p.color!=c)*6+p.piece_type-1)+(s^tr) for s,p in b.piece_map().items())
def material(b):
 return sum(w*(len(b.pieces(i,b.turn))-len(b.pieces(i,not b.turn))) for i,w in enumerate([0,100,320,330,500,900]) if i>0)
def export(raw,path):
 a=Path(raw).read_bytes();id=hashlib.sha256(a).hexdigest()
 data=a+id.encode()
 Path(path).write_bytes(data)
 return id
class Model:
 def __init__(self,path):
    x=Path(path).read_bytes()
    self.id=hashlib.sha256(x[:-64]).hexdigest()
    assert x[-64:]==self.id.encode()
    _,_,self.w,self.b,*_,self.intercept=struct.unpack_from('<12i',x)
    w=self.w
    self.table=list(struct.iter_unpack('<%dh'%w,x[48:-64]))
    self.bias=self.table[-3]
 def run(self,b):
    a=[[u+sum(self.table[j][i] for j in ids) for i,u in enumerate(self.bias)] for ids in rows(b,self.b)]
    n=self.intercept*8192
    for v,h in zip(a[::1 if b.turn else -1],self.table[-2:]):
        n+=sum(((max(0,min(1024,r))**2+64)//128)*y for r,y in zip(v,h))
    value=material(b)+(1 if n>=0 else -1)*((abs(n)+32768)//65536)
    return max(-26000,min(26000,value)),a
class NeuralClient(Client):
 def __init__(self,exe,path):
    self.model=model(path)
    import threading,queue
    self.p=p=sp.Popen([exe,path,self.model.id],cwd=root/'out',stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1)
    self.q=q=queue.Queue()
    def worker():
        for line in p.stdout:q.put(line.strip())
        q.put(None)
    threading.Thread(target=worker,daemon=True).start()
    self.send('uci');assert 'id name Janus 0.1' in self.until('uciok')
    self.ready()
 def until(self,key):
    z=super().until(key)
    if key=='uciok':assert any(s.endswith(' '+self.model.id) for s in z)
    return z

class LinearModel:
 def __init__(self,path):
    data=Path(path).read_bytes()
    self.id=hashlib.sha256(data[:-64]).hexdigest()
    assert data[-64:]==self.id.encode()
    header=struct.unpack_from('<12i',data)
    self.b,self.h=header[2:4]
    assert self.b in (0,1,4) and self.h in (0,1)
    self.offset=header[-1]
    self.w=struct.unpack_from('<16i',data,48)
    self.delta=struct.unpack('<%di'%((len(data)-176)//4),data[112:-64])
 def run(self,b):
    q=self.offset+64*material(b)
    if self.h:
        pos,neg=both(b,b.turn)
        q+=sum(u*(x-y) for x,y,u in zip(pos[1:17],neg[1:17],self.w))
    if self.b:
        groups=list(rows(b,self.b))
        own,opp=groups[::1 if b.turn else -1]
        q+=sum(self.delta[j%768] for j in own)
        if self.b==4:q+=sum(self.delta[768+j] for j in own)+sum(self.delta[3840+j] for j in opp)
    cp=(1 if q>=0 else -1)*((abs(q)+32)//64)
    return max(-26000,min(26000,cp)),None
def model(path):
 with Path(path).open('rb') as f:magic=f.read(4)
 return (Model if magic==b'JN20' else LinearModel)(path)
