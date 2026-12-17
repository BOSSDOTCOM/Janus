"""Checkpoints for timed, diagnostic and analysis acquisitions. Never silently replace a line."""
from util20 import *
import zlib
def target(group,b):return R/'measure'/group/str(b)
def receipt(group,b):
 f=target(group,b);q=obj(f/'receipt.json')
 assert q['group']==group and q['piece']==str(b) and q['sha']==sha(f/'data.z')
 return q
def readblock(group,b):
 f=target(group,b);q=receipt(group,b)
 raw=zlib.decompress((f/'data.z').read_bytes())
 assert raw.endswith(b'\n')
 l=raw.splitlines()
 assert q['segments'][0]['begin']==0 and q['segments'][-1]['end']==len(l)
 last=0
 for s in q['segments']:
    assert last==s['begin'] and s['end']>last and s['seconds']>=0
    assert hashlib.sha256(b''.join(r+b'\n' for r in l[last:s['end']])).hexdigest()==s['sha']
    last=s['end']
 assert len(l)==q['n']
 for j,(v,k) in enumerate(zip(l,q['keys'],strict=True)):
    r=json.loads(v)
    assert r['id']==k and r['index']==j and 0<=r['elapsed']
    yield r['result']
def execute(group,b,keys,fn,validate,stop_at=None):
 f=target(group,b);last=f/'receipt.json'
 f.mkdir(parents=True,exist_ok=True)
 if last.exists():
    q=receipt(group,b);assert keys==q['keys']
    for k,v in zip(keys,readblock(group,b),strict=True):validate(k,v)
    return q
 pending=list(f.glob('*.part'))
 if pending:raise RuntimeError('unclosed observation, reconcile before resume '+str(pending[0]))
 sealed=sorted(f.glob('segment-*.json'))
 attempts=[]
 if (f/'data.z').exists():raise RuntimeError('unclosed data '+str(f))
 raw=b'';i=0
 for x in sealed:
    meta=obj(x);p=x.with_suffix('.raw')
    assert meta['sha']==sha(p) and meta['begin']==i
    x0=p.read_bytes()
    for s in x0.splitlines():
        y=json.loads(s);assert y['index']==i and y['id']==keys[i];validate(keys[i],y['result']);i+=1
    assert i==meta['end']
    raw+=x0;attempts.append(meta)
 tmp=f/'inflight.part'
 start=utc();t=clock();at=i
 with tmp.open('xb') as stream:
    for j,k in enumerate(keys[i:],i):
        t1=clock()
        result=fn(k)
        elapsed=clock()-t1
        stream.write(enc(dict(index=j,id=k,result=result,elapsed=elapsed))+b'\n')
        stream.flush();validate(k,result)
        at=j+1
        if stop_at==at:break
 closed=f/f'segment-{len(sealed):03d}.raw'
 tmp.rename(closed)
 m=dict(begin=i,end=at,start=start,stop=utc(),seconds=clock()-t,sha=sha(closed),pid=os.getpid())
 put(closed.with_suffix('.json'),m);attempts.append(m)
 raw+=closed.read_bytes()
 if at<len(keys):raise InterruptedError(f'incomplete {f}')
 put(f/'data.z',zlib.compress(raw,6))
 x=zlib.decompress((f/'data.z').read_bytes())
 assert x==raw and len(x.splitlines())==len(keys) and len(set(keys))==len(keys)
 for k,l in zip(keys,x.splitlines(),strict=True):
    y=json.loads(l)
    assert y['id']==k;validate(k,y['result'])
 q=dict(group=group,piece=str(b),sha=sha(f/'data.z'),keys=keys,n=len(keys),segments=attempts)
 put(last,q)
 if len(attempts)==1:
    tmp=O/'raw-duplicate'/group/str(b)
    tmp.mkdir(parents=True,exist_ok=True);closed.rename(tmp/'segment-000.raw')
 return receipt(group,b)
def read(group):
 fs=sorted((R/'measure'/group).glob('*/receipt.json'))
 assert fs,group
 for f in fs:yield from readblock(group,f.parent.name)
def exercise():
 a='dry';b='resume';seen=[]
 def verify(k,v):assert k*k==v
 def work(k):seen.append(k);return k*k
 args=[a,b,list(range(11)),work,verify]
 if not (target(a,b)/'receipt.json').exists():
    try:execute(*args,stop_at=4)
    except InterruptedError:pass
    assert seen==[0,1,2,3]
    execute(*args);assert seen==list(range(11))
 a0=seen[:];execute(*args);assert seen==a0
 assert list(read(a))==[j*j for j in range(11)]
 print('PASS diagnostic restart after 4 rows')
if __name__=='__main__':exercise()
