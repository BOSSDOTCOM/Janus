"""Independent reconstruction of paid questions, identities and worker-time accounts.
Only reads purchased corpora with complete closure. No opinions, losses or weights exposed.
"""
from pathlib import Path
import datetime as dt, ctypes, hashlib, json, math, os, struct, sys, zlib
from collections import Counter
here=Path(__file__).resolve().parent
records=here/'verification/invoices'
def pin():
    if not ctypes.windll.kernel32.SetProcessAffinityMask(ctypes.c_void_p(-1),1):raise OSError('cannot reserve core')
def load(p):return json.loads((here/p).read_bytes())
def fix(p,x):
    s=json.dumps(x,separators=(',',':'),allow_nan=False).encode()
    p=here/p;p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():assert p.read_bytes()==s,p
    else:
        a=p.with_suffix('.next')
        with a.open('xb') as f:f.write(s)
        a.rename(p)
def hours(a,b):return (dt.datetime.fromisoformat(b)-dt.datetime.fromisoformat(a)).total_seconds()
def sha(x):return hashlib.sha256(x).hexdigest()
def source(a):
    dose=(here/'corpora'/f'{a}.z').read_bytes()
    note=load('corpora/'+a+'.json')
    assert sha(dose)==note['sha']
    text=zlib.decompress(dose)
    assert load('verification/mailbox/'+a+'.json')['history']==sha(text)
    n=0
    for b in text.splitlines():
        i,arm,month,white,black,elo,v,offset,continuation=b.split(b' ',8)
        assert arm.decode()==a and offset.endswith(b',')
        plays=continuation.split()
        for x in offset[:-1].split(b','):
            t=int(x)
            assert 0<t<=len(plays)
            yield b'startpos moves '+b' '.join(plays[:t])+b'\n'
            n+=1
    assert note['n']==n
def scan(data,segments):
    size=len(data)
    start=n=queries=nodes=absent=mates=k=0
    read=struct.Struct('<HhiBIIB').unpack_from
    for step in segments:
        assert n==step['begin']
        old=start
        while n<step['end']:
            width,cp,mate,d,m,t,l=read(data,start)
            assert width==16+2*l and l>0
            assert (d==0)==(cp==32767)
            if mate:
                assert cp==(10000-abs(mate))*(1 if mate>0 else -1)
                mates+=1
            if not d:absent+=1
            queries+=t;nodes+=m
            start+=width+2;n+=1
        assert sha(data[old:start])==step['sha']
    assert start==size
    return dict(n=n,reported=nodes,query_us=queries,mates=mates,missing=absent)
def invoice(a):
    history=source(a)
    events=Counter();decompression=hashlib.sha256()
    hdr=load('corpora/'+a+'.json')
    learner=a.startswith('f')
    batch=(hdr['n']+4999)//5000
    receipts=[load(f'charges/{a}-{j}.json') for j in range(5)] if learner else []
    times=[0.0]*5;lanes=[[] for _ in range(5)]
    size=0;gap=0.;segments=0
    for i in range(batch):
        j=i%5
        key=f'{i:04}'
        folder=here/'paid'/a/key
        f=folder/'done.json'
        b=load(f);desc=b['job']
        z=(folder/'records.z').read_bytes()
        assert sha(z)==b['sha']
        size+=len(z)
        tape=zlib.decompress(z);decompression.update(tape)
        n=min(5000,hdr['n']-5000*i)
        payload=hashlib.sha256()
        for t in range(n):payload.update(next(history))
        assert desc=={'id':i,'inputs':payload.hexdigest(),'nodes':3072,'size':n}
        q=scan(tape,b['segments'])
        assert q==b['check'] and q['n']==n
        assert q['query_us']*1e-6<=b['seconds']+.01
        assert sum(k['seconds'] for k in b['segments'])<=b['seconds']+.001
        for k,s in enumerate(b['segments']):
            segments+=1
            assert load(folder/f'segment{k}.json')==s and s['job']==desc
            gap=max(gap,abs(hours(s['utc'],s['finish'])-s['seconds']))
            if learner:assert s['cpu']==2*j+2
            lanes[j].append([s['utc'],s['finish']])
        times[j]+=b['seconds'];events.update(q)
        if learner:
            assert receipts[j]['done'][key]==sha(f.read_bytes())
    assert next(history,None) is None
    third=load('verification/mailbox/'+a+'.json')
    assert decompression.hexdigest()==third['labels']
    assert events['query_us']==third['stats']['paid']
    assert hdr['n']==events['n']==third['stats']['queries']
    recharged=0
    if learner:
        for j,r in enumerate(receipts):
            assert r['cpu']==2+2*j and r['questions']==210000 and len(r['done'])==42
            assert r['seconds']+.1>=times[j]
            gap=max(gap,abs(hours(r['utc'],r['finish'])+r['preResume']-r['seconds']))
            recharged+=r['preResume']
    assert gap<1,(a,gap)
    laneSeconds=sum(r['seconds'] for r in receipts)
    beginnings=[r['utc'] for r in receipts] or [t[0] for u in lanes for t in u]
    ends=[r['finish'] for r in receipts] or [t[1] for u in lanes for t in u]
    duration=max(laneSeconds,sum(times))
    return dict(a=a,blocks=batch,segments=segments,charges=dict(events),nominalNodes=3072*hdr['n'],bytes=size,
                started=min(beginnings),ended=max(ends),window=hours(min(beginnings),max(ends)),
                eligible=third['stats']['eligible'],games=hdr['games'],blockSeconds=sum(times),
                laneSeconds=laneSeconds,debit=duration,resumedSeconds=recharged,maxClockDifference=gap)
def subjects():return ['f%02d'%j for j in range(24)]
def audit(a):
    q=invoice(a)
    fix(records/(a+'.json'),q)
    print('PASS paid identities',a,q['charges']['n'],'seconds',round(q['debit'],3),flush=True)
def rollout(full=False):
    pin()
    for a in subjects():
        if full or (not (records/(a+'.json')).exists() and (here/'verification/mailbox'/f'{a}.json').exists()):audit(a)
def pilot():
    pin()
    for a in ['sel','pilot0','pilot1']:audit(a)
def full():rollout(True)
if __name__=='__main__':
    for op in sys.argv[1:]:globals()[op]()
