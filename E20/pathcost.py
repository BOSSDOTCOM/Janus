"""Measure policy cost on actual static-demand sequences. No protected input before the player lock."""
from free20 import *
from build20 import generate,replace
def probe(port=False):return O/'replaycost'/('p.exe' if port else 'n.exe')
def compile():
 pin(0)
 d=probe().parent
 generate(d,experiment=True)
 h=(d/'play.h').read_text()
 h=replace(h,'void child(int ply,const Board& parent,Move m,const Board& b){','void child(int ply,const Board& parent,Move m,const Board& b){logging20::edge(ply,m);')
 h=replace(h,'return eval.get(b,p);','return logging20::leaf(p,eval.get(b,p));')
 (d/'play.h').write_bytes(h.encode())
 (d/'main.cpp').write_bytes((R/'pathcost.cpp').read_bytes())
 hashes=[]
 for p in (False,True):
    hashes.append(build(d/'main.cpp',probe(p),'-lbcrypt','-DWIDTH=64','-DBUCKETS=1','-DPOLICY=1',portable=p))
 put('verification/trace-identity.json',hashes)
class Cost:
 def __init__(self,fit,portable):
    assert sha(probe(portable))==obj('verification/trace-identity.json')[int(portable)]
    args=[]
    for k in ('Neural','Additive'):
        m=file(fit,k)
        args.extend([m,model(m).id])
    self.p=sp.Popen([probe(portable),*args],text=True,stdin=sp.PIPE,stdout=sp.PIPE)
    self.header=json.loads(self.p.stdout.readline())
 def __enter__(self):return self
 def __exit__(self,*exc):
    self.p.stdin.close();assert self.p.wait(10)==0
 def query(self,p,seed):
    self.p.stdin.write(' '.join([str(seed),*p])+'\n');self.p.stdin.flush()
    v=self.p.stdout.readline()
    assert v,(self.p.poll(),p)
    return json.loads(v)
def group(a,portable):return 'path-'+a+'-'+('x64' if portable else 'native')
def baseline(a):
 return {r['i']:next(z['final']['Neural-none'] for z in r['arms'] if z['d']==4) for r in blocks.read(sets(a,0))}
def validate_trace(i,v,ref):
 assert v['i']==i
 for key in ('score','n','evals','changes','pv'):assert ref[key]==v[key],(key,i,v[key],ref[key])
 assert len(v['raw'])==72 and len(v['kernels'])==18
 for rows in ('raw','kernels'):
    r=v[rows];n=len(r)//2
    g=2 if rows=='raw' else 1
    assert [z[:g] for z in r[:n]]==[z[:g] for z in r[:n-1:-1]]
    assert all(q[g]>0 for q in r)
 for f,c,m,total in v['thinned']:
    assert c<=v['evals'] and m<=v['changes'] and (f<8 or (v['checksum']==total and c==v['evals']))
    for s,j,ns,observed in v['raw']:
        if s==f:assert observed==total*v['passes']
def sample(a,port):return [i for i in indices(a) if not port or a==DEVELOP or i%4==0]
def gathercost(a,fit,port):
 base=baseline(a)
 idx=sample(a,port);random.Random(19592+len(a)).shuffle(idx)
 with Cost(fit,port) as e:
    e.query(['e2e4'],1505)
    for j in range(0,len(idx),10):
        piece=f'{j:04}'
        def capture(i):return dict(e.query(roots(a)[i]['path'],88165+i),i=i)
        groupname=group(a,port)
        header=blocks.target(groupname,piece)/'startup.json'
        if j==0 and not header.exists():put(header,e.header)
        blocks.execute(groupname,piece,idx[j:j+10],capture,lambda i,v:validate_trace(i,v,base[i]))
        print(groupname,j,utc(),flush=True)
def checkcost(a,fit,port,repeat):
 base=baseline(a)
 ix=[];metadata=obj(blocks.target(group(a,port),'0000')/'startup.json')
 with ExitStack() as x:
    if repeat:
        e=x.enter_context(Cost(fit,port));assert e.header['bytes']==metadata['bytes']
    for q in blocks.read(group(a,port)):
        i=q['i'];validate_trace(i,q,base[i]);ix.append(i)
        if repeat:
            val=e.query(roots(a)[i]['path'],88165+i)
            for k in q:
                if k not in ['i','kernels','raw']:assert q[k]==val[k]
            assert [r[:2] for r in q['raw']]==[r[:2] for r in val['raw']]
 assert sorted(ix)==sample(a,port)
 print('PASS',group(a,port),len(ix),metadata['bytes'],flush=True)
def run():
 authorized();pin(4)
 for a in ORD:
    for port in [False,True]:gathercost(a,DEMO,port)
def trial():
 pin(0)
 for port in [False,True]:
    gathercost(DEVELOP,'pilot0',port)
    checkcost(DEVELOP,'pilot0',port,True)
if __name__=='__main__':
 for op in sys.argv[1:]:globals()[op]()
