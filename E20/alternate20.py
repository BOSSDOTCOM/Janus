"""Independent input and admission audit. Does not run a teacher or train any player."""
from fit20 import *
def compile():
 pin(0)
 digest=build('E20/alternate.cpp',O/'alternate.exe',portable=True)
 put('verification/mailbox.json',dict(sha=digest))
def extract(a):
 exe=O/'alternate.exe'
 assert sha(exe)==obj('verification/mailbox.json')['sha']
 p=O/'mailbox'/a;p.mkdir(exist_ok=True,parents=True)
 h=p/'history';ticket=p/'labels'
 h.write_bytes(zlib.decompress(book(a).read_bytes()))
 assert sha(book(a))==obj('corpora/'+a+'.json')['sha']
 batch=[];unzip=hashlib.sha256()
 with ticket.open('wb') as f:
    for j,b in enumerate(sorted(chunk(a).glob('*/records.z'))):
        item=obj(b.parent/'done.json')
        assert item['job']['id']==j and item['sha']==sha(b)
        raw=zlib.decompress(b.read_bytes())
        f.write(raw);unzip.update(raw)
        batch.append(item['check'])
 count=sum(q['n'] for q in batch)
 assert count==obj('corpora/'+a+'.json')['n']
 x=json.loads(sp.check_output([exe,h,ticket,p/'scored',p/'map']))
 assert x['games']==obj('corpora/'+a+'.json')['games']
 assert x['queries']==count and x['paid']==sum(v['query_us'] for v in batch)
 assert (p/'map').stat().st_size==4*x['eligible'] and (p/'scored').stat().st_size==104*x['eligible']
 return dict(train=sha(p/'scored'),lookup=sha(p/'map'),history=sha(h),labels=unzip.hexdigest(),stats=x)
def name(a):return R/'verification/mailbox'/(a+'.json')
def audit(a,run=False):
 if run or not name(a).exists():put(name(a),extract(a))
 x=obj(name(a));y=obj('derived/'+a+'.json')
 assert x['train']==y['hashes']['train'] and x['labels']==y['paid'] and x['history']==y['source']
 assert x['stats']['eligible']==y['derived']['accepted'] and x['stats']['checked']==y['derived']['checks']
def demo():
 pin(0);compile()
 for a in ['sel','pilot0','pilot1']:
    audit(a,True);print(a,'PASS',flush=True)
def bench(a):
 pin(0)
 q=name(a)
 assert a in runs() and len(list((R/'charges').glob(a+'-*.json')))==5
 for i in range(5):
    x=obj('charges/'+a+'-'+str(i)+'.json')
    assert len(x['done'])==42 and x['questions']==210000
    assert all(sha(chunk(a)/p/'done.json')==v for p,v in x['done'].items())
 s=utc();t=clock()
 if not q.exists():
    put(q,extract(a))
    put(q.with_suffix('.cost'),dict(began=s,seconds=clock()-t,ended=utc()))
 print(a,'verified raw identities',round(clock()-t,2),flush=True)
def checkpaid():
 pin(0)
 for a in runs():
    if len(list((R/'charges').glob(a+'-*.json')))<5:break
    if not name(a).exists():bench(a)
def lane(j):
 pin(2+2*j)
 for i,a in enumerate(runs()):
    if i%5==j:audit(a,True)
def compare():
 pin(0)
 for a in runs():audit(a)
 print('PASS full byte parity',len(runs()))
def rebuild():
 demo()
 with cf.ProcessPoolExecutor(5) as pool:list(pool.map(lane,range(5)))
 compare()
if __name__=='__main__':globals()[sys.argv[1]]()
