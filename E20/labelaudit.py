"""Audit direct labels with fresh single-threaded calls after player lock. Cannot enter the training data."""
from opinions20 import *
from formats import structrow
import alternate20 as alt
import array
def plan(a):
 audit=obj(alt.name(a))
 n=audit['stats']['queries']
 picks=random.Random('e20-paid-audit-'+a).sample(range(n),128)
 return {i:j<32 for j,i in enumerate(picks)}
def requests(a):
 ix=plan(a)
 patient={}
 cursor=0
 for r in records(a):
    for g in r['indices']:
        if cursor in ix:
            patient[cursor]=dict(fit=a,index=cursor,game=r['game'],path=r['moves'][:g],winner=r['result'],more=ix[cursor])
        cursor+=1
 assert len(patient)==len(ix)
 lookup=O/'mailbox'/a/'map'
 if not lookup.exists():alt.audit(a,True)
 assert sha(lookup)==obj(alt.name(a))['lookup']
 nth=array.array('i');nth.frombytes(lookup.read_bytes())
 import bisect
 f=None
 for t,v in patient.items():
    if t//BATCH!=f:
        f=t//BATCH
        buf=zlib.decompress((chunk(a)/f'{f:04}'/'records.z').read_bytes())
        answers=list(unpack(buf))
    q=answers[t%BATCH][0]
    k=bisect.bisect_left(nth,t)
    yes=k<len(nth) and nth[k]==t
    v.update(first=q,keep=k if yes else None)
    if yes:
        with (O/(a+'.train')).open('rb') as src:
            src.seek(k*104)
            assert src.read(104)==structrow(board(v['path']),q['cp'])
 return patient
def inspect_one(i,v,src):
 assert src==v['source'] and i==src['index']
 for n,w in zip([3072,24576] if src['more'] else [3072],v['opinions'],strict=True):verify_one(src['path'],n,w)
 b=board(src['path']);q=src['first']
 m=b.parse_uci(q['pv'][0])
 assert (src['keep'] is not None)==(abs(q['cp'])<=1500 and not q['mate'] and not b.is_check() and not b.is_capture(m) and not m.promotion)
def reread(a,e):
 src=requests(a)
 def action(i):
    v=src[i]
    return dict(source=v,opinions=[consult(e,v['path'],n) for n in ([3072,24576] if v['more'] else [3072])])
 blocks.execute('audit-label',a,list(src),action,lambda i,v:inspect_one(i,v,src[i]))
 print('check',a,utc(),flush=True)
def validate_all(names):
 time=0;cnt=Counter();diffs=[]
 for a in names:
    src=requests(a);seen=set()
    for v in blocks.readblock('audit-label',a):
        i=v['source']['index'];assert i not in seen;seen.add(i)
        inspect_one(i,v,src[i])
        old=v['source']['first'];q=v['opinions'][0]
        time+=sum(r['us'] for r in v['opinions'])
        cnt['n']+=1
        if old['d']==0:
            cnt['oldMissing']+=1
            same=not q['answer'] and old['pv']==[q['best']]
        else:same=old==q['answer']
        if same:cnt['identical']+=1
        else:diffs.append([a,i,old,condensed(q)])
        if len(v['opinions'])==2:
            h=v['opinions'][1]
            cnt['higher']+=1
            if h['answer'] and old['d'] and not old['mate'] and not h['answer']['mate']:
                cnt['both']+=1
                cnt['firstDiff']+=old['pv'][0]!=h['best']
                cnt['sumAbs']+=abs(old['cp']-h['answer']['cp'])
                cnt['signDiff']+=old['cp']*h['answer']['cp']<0
                cnt['large']+=abs(old['cp']-h['answer']['cp'])>=100
    assert seen==set(src)
 return dict(counts=cnt,us=time,differences=diffs)
def check():
 authorized()
 x=validate_all(runs())
 put('checks/teacher-audit.json',x)
 print('repeated',x['counts']['n'],x['counts']['identical'],'same complete answer or same abstention',flush=True)
def lane(j):
 pin(2+2*j)
 with Analyst(1) as e:
    for a in runs()[j::5]:reread(a,e)
def run():
 authorized();pinned()
 with cf.ProcessPoolExecutor(5) as pool:list(pool.map(lane,range(5)))
 check()
def trial():
 pin(0);pinned()
 with Analyst(1) as e:reread('sel',e)
 replaydev()
def replaydev():
 x=validate_all(['sel'])
 put('verification/audit-dev.json',x)
 print(x['counts'])
if __name__=='__main__':globals()[sys.argv[1]]()
