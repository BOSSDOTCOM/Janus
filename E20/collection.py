"""Stable disjoint source games and role-local paid analyst blocks."""
from analyst import *
import zlib,itertools,struct,concurrent.futures as cf
from contextlib import contextmanager
BATCH=5000
def book(label):return R/'corpora'/(label+'.z')
def records(label):
 for row in zlib.decompress(book(label).read_bytes()).decode('ascii').splitlines():
    g,a,m,w,b,e,r,p,*u=row.split()
    assert a==label
    yield dict(game=g,month=m,players=[w,b],elo=int(e),result=int(r),indices=list(map(int,p[:-1].split(','))),moves=u)
def paths(label):
 for z in records(label):
    for i in z['indices']:yield z['moves'][:i]
def reserve(label,n=None):
 src=O/'picks'/(label+'.txt')
 assert sha(src)==json.loads((O/'picks/receipt').read_bytes())['outputs'][src.name]
 data=[];total=0
 with src.open('rb') as f:
    for line in f:
        row=line.split(b' ',8);count=row[7].count(b',')
        if n and total+count>n:
            count=n-total
            row[7]=b','.join(row[7].split(b',')[:count])+b','
        data.append(b' '.join(row));total+=count
        if n==total:break
 assert n==total or n is None
 raw=b''.join(data);put(book(label),zlib.compress(raw,6))
 assert zlib.decompress(book(label).read_bytes())==raw
 put('corpora/'+label+'.json',dict(n=total,games=len(data),sha=sha(book(label)),source=sha(src)))
 print('frozen',label,len(data),total,flush=True)
def qmoves(p):
 return [(ord(m[0])-97+8*(int(m[1])-1))*512+(ord(m[2])-97+8*(int(m[3])-1))*8+(' nbrq'.index(m[4]) if len(m)>4 else 0) for m in p]
def uci(k):
 assert k<32768 and k%8<=4
 return chess.square_name(k//512)+chess.square_name(k//8%64)+(' nbrq'[k%8] if k%8 else '')
def frame(a,us):
 payload=struct.pack('<hiBIIB',a['cp'],a['mate'] or 0,a['d'],a['n'],us,len(a['pv']))+struct.pack('<%dH'%len(a['pv']),*qmoves(a['pv']))
 return struct.pack('<H',len(payload))+payload
def unpack(blob):
 p=0
 while p<len(blob):
    k=struct.unpack_from('<H',blob,p)[0];p+=2
    cp,mate,d,n,us,sz=struct.unpack_from('<hiBIIB',blob,p)
    assert k==16+2*sz and len(blob)>=p+k and sz and ((d>=1 and n>0 and cp!=32767) or (d==0 and cp==32767))
    pv=[uci(q) for q in struct.unpack_from('<%dH'%sz,blob,p+16)]
    yield dict(cp=cp,mate=mate or None,d=d,n=n,pv=pv),us
    p+=k
def check_chunk(blob,n):
 z=list(unpack(blob))
 assert len(z)==n
 for a,t in z:
    assert frame(a,t)
    if a['mate']:assert a['cp']==(10000-abs(a['mate']))*(1 if a['mate']>0 else -1)
 return dict(n=n,reported=sum(a['n'] for a,t in z),query_us=sum(t for a,t in z),mates=sum(bool(a['mate']) for a,t in z),missing=sum(a['d']==0 for a,t in z))
def chunk(pos):
 return R/'paid'/pos
def block(cpu,folder,id,items,nodes,reader,interrupt=0):
 # Completed segments are never replaced. A partial without its receipt first needs a manual reconciliation.
 path=folder/('%04d'%id)
 path.mkdir(exist_ok=True,parents=True)
 t=clock()
 keys=hashlib.sha256(('\n'.join(items)+'\n').encode()).hexdigest()
 job=dict(id=id,inputs=keys,nodes=nodes,size=len(items))
 def receipt():
    q=obj(path/'done.json')
    assert q['job']==job and q['sha']==sha(path/'records.z')
    return q
 if (path/'done.json').exists():return receipt()
 for f in path.glob('*.part'):raise RuntimeError(f'unclosed segment {f}, quarantine first')
 old=sorted(path.glob('segment*.json'))
 prior=[];raw=b''
 for j,f in enumerate(old):
    q=obj(f);fbin=path/f'seg{j}.raw'
    assert q['job']==job and q['sha']==sha(fbin)
    prior.append(q);raw+=fbin.read_bytes()
 i=len(list(unpack(raw)))
 start=utc();tmp=path/'running.part'
 with tmp.open('xb') as fh,reader() as e:
    k=i
    for pos in items[i:]:
        x=clock()
        a=e.answer(pos,nodes)
        fh.write(frame(a,round((clock()-x)*1e6)));k+=1
        if interrupt and k==interrupt:break
 fbin=path/f'seg{len(old)}.raw';tmp.rename(fbin)
 seg=dict(utc=start,finish=utc(),job=job,cpu=cpu,worker=os.getpid(),begin=i,end=k,sha=sha(fbin),seconds=clock()-t)
 put(path/f'segment{len(old)}.json',seg)
 prior.append(seg);raw+=fbin.read_bytes()
 if k<len(items):raise InterruptedError
 stats0=check_chunk(raw,k)
 put(path/'records.z',zlib.compress(raw,3))
 assert zlib.decompress((path/'records.z').read_bytes())==raw
 put(path/'done.json',dict(job=job,segments=prior,sha=sha(path/'records.z'),check=stats0,seconds=clock()-t+sum(p['seconds'] for p in prior[:-1])))
 # Only the uncompressed duplicate is scratch. Keep interrupted segments.
 answer=receipt()
 if folder.parent==R/'paid' and len(prior)==1:
    scratch=O/'backup'/folder.name
    scratch.mkdir(parents=True,exist_ok=True)
    fbin.rename(scratch/f'{id:04}.raw')
 return answer
def replay(label):
 for f in sorted(chunk(label).glob('*/records.z')):yield from unpack(zlib.decompress(f.read_bytes()))
def verify(label,nodes=3072,check=True):
 it=iter(paths(label));n=0;sec=0.;count=Counter()
 for i,f in enumerate(sorted(chunk(label).glob('*/done.json'))):
    paths0=[position(x) for x in itertools.islice(it,BATCH)]
    h=hashlib.sha256(('\n'.join(paths0)+'\n').encode()).hexdigest()
    q=obj(f)
    assert f.parent.name==f'{i:04}' and q['job']==dict(id=i,inputs=h,nodes=nodes,size=len(paths0))
    assert sha(f.parent/'records.z')==q['sha']
    if check:assert q['check']==check_chunk(zlib.decompress((f.parent/'records.z').read_bytes()),len(paths0))
    count.update(q['check'])
    n+=len(paths0);sec+=q['seconds']
 assert not next(it,None) and count['n']==n
 print(label,n,'seconds',round(sec,3),flush=True)
 return dict(seconds=sec,totals=count)
def worker(labels,idx,jobs,nodes):
 cpu=2+2*idx;pin(cpu)
 for a in labels:
    it=iter(paths(a));i=0
    while q:=list(itertools.islice(it,BATCH)):
        if i%jobs==idx:
            z=block(cpu,chunk(a),i,list(map(position,q)),nodes,Analyst)
            print(utc(),a,i,cpu,len(q),round(z['seconds'],2),flush=True)
        i+=1
def gather(labels,jobs=5,nodes=3072):
 pinned();start=clock()
 print('start',labels,utc(),os.getpid(),flush=True)
 with cf.ProcessPoolExecutor(jobs) as pool:
    futures=[pool.submit(worker,labels,i,jobs,nodes) for i in range(jobs)]
    for r in futures:r.result()
 print('done',round(clock()-start,3),utc(),flush=True)
def recovery():
 pinned()
 folder=R/'smoke/restart'
 items=[position(x) for x,y in obj('smoke/queries.json')[:12]]
 if not folder.exists():
    try:block(2,folder,0,items,1800,Analyst,5)
    except InterruptedError:pass
    assert not (folder/'0000/done.json').exists()
    q=block(2,folder,0,items,1800,Analyst)
    assert [(j['begin'],j['end']) for j in q['segments']]==[(0,5),(5,12)]
    assert q==block(2,folder,0,items,1800,None)
 z=list(unpack(zlib.decompress((folder/'0000/records.z').read_bytes())))
 if 'offline' not in sys.argv:
    with Analyst() as e:
        for (a,_),pos in zip(z,items):assert e.answer(pos,1800)==a
 print('PASS restart 5+7 and frozen idempotence')
if __name__=='__main__':
 op=sys.argv[1];labels=sys.argv[2:]
 if op=='test':pin(2);recovery()
 if op=='reserve':
    for a in labels:reserve(a)
 if op=='buy':gather(labels)
 if op=='verify':
    for a in labels:verify(a)
