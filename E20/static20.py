"""Score every rater on every state sampled in the main test and validate each producer's report."""
from opinions20 import *
from formats import structrow,material
from corners20 import rectangle
import struct
def truth(b,q):
 if q['answer'] is None:return None
 x=q['answer'];m=b.parse_uci(x['pv'][0])
 noisy=b.is_capture(m) or bool(m.promotion)
 return dict(cp=x['cp'],mate=x['mate'],noisy=noisy,quiet=not noisy and not b.is_check() and x['mate'] is None and abs(x['cp'])<=1500,d=x['d'],first=m.uci())
def items(a):
 for x in blocks.read(opgroup(a)):
    i=x['i'];z=roots(a)[i];p=z['path']
    for h in [None]+x['leaf']:
        if h is None:trail=[];qs=[v['free'] for v in x['choice']]
        else:trail=h['pv'];qs=h['labels']
        b=board(p+trail)
        y=dict(a=a,i=i,ply=len(p+trail),pv=trail,fen=b.fen(),producer='root' if h is None else h['player'],count=1 if h is None else h['seen'],slot=-1 if h is None else h['slot'],black=not b.turn,check=b.is_check(),size=b.occupied.bit_count(),material=material(b),labels=[truth(b,q) for q in qs])
        if h is None and 'winner' in z:y['outcome']=z['winner']*(1 if b.turn else -1)
        if h is not None:y['cp']=h['cp']
        yield b,y
 if a in ORD or a==DEVELOP:
    for x in blocks.read(rectangle(a)):
        i=x['i'];z=roots(a)[i];p=z['path']
        for j,corner in enumerate(x['qs']):
            trail=corner['path'];b=board(p+trail)
            yield b,dict(a=a,i=i,pv=trail,ply=len(p)+len(trail),fen=b.fen(),producer='corner',count=1,slot=j,black=not b.turn,check=b.is_check(),size=b.occupied.bit_count(),material=material(b),labels=[truth(b,q) for q in corner['op']])
def locate(dev):return R/('verification/score-dev' if dev else 'measurement/score')
def matrix(dev=False):
 pin(0)
 if not dev:authorized()
 folder=locate(dev)
 scratch=O/'union'
 scratch.mkdir(parents=True,exist_ok=True)
 selector=DEVELOP if dev else 'test'
 rows0=[];payload=scratch/(selector+'.bin')
 assert sha(O/'predict.exe')==contract()['trainers']['predict.exe']
 pilot=View('pilot0' if dev else DEMO)
 proof=[]
 with payload.open('wb') as f:
    for a in ([DEVELOP] if dev else CROSS):
        for b,y in items(a):
            q=pilot.all(b)
            y['H']=q['H']
            if 'cp' in y:assert q[y['producer']]==y['cp']
            if y['producer']=='root':assert 'cp' not in y
            cp=y['labels'][0]['cp'] if y['labels'][0] else 32767
            f.write(structrow(b,cp))
            proof.append(q);rows0.append(y)
 put(folder/'rows.z',zlib.compress(enc(rows0),6))
 x={}
 for a in (['pilot0'] if dev else runs()):
    for k in kinds():
        m=file(a,k);v=m.parent/'reference.bin';dest=scratch/'scores.bin'
        w,b=families[contract()[k]['name']]
        meta=json.loads(sp.check_output([O/'predict.exe',payload,m,v,str(w),str(b),dest]))
        result=dest.read_bytes()
        assert len(result)==12*len(rows0)
        who=model(m)
        for i,(row,(y,cp,label)) in enumerate(zip(rows0,struct.iter_unpack('<fii',result),strict=True)):
            if dev or a==DEMO:expected=proof[i][k]
            elif i%317==int(a[1:]):expected=who.run(chess.Board(row['fen']))[0]
            else:expected=cp
            assert math.isfinite(y) and abs(cp)<=26000 and cp==expected
            assert label==(row['labels'][0]['cp'] if row['labels'][0] else 32767)
        name=a+'-'+k
        x[name]=dict(float=sha(v),file=sha(m),report=meta,raw=sha(dest))
        put(folder/(name+'.z'),zlib.compress(result,6))
 print('PASS static panel',len(rows0),len(x),flush=True)
 put(folder/'mapping.json',dict(n=len(rows0),input=sha(payload),matrix=x))
def array(a,k,dev=False):
 folder=locate(dev)
 name=a+'-'+k
 meta=obj(folder/'mapping.json')
 data=zlib.decompress((folder/(name+'.z')).read_bytes())
 assert hashlib.sha256(data).hexdigest()==meta['matrix'][name]['raw']
 r=list(struct.iter_unpack('<fii',data));assert len(r)==meta['n']
 return r
def unpack_union(dev=False):
 folder=locate(dev)
 rows0=json.loads(zlib.decompress((folder/'rows.z').read_bytes()))
 for x in rows0:x['scores']={}
 for a in (['pilot0'] if dev else runs()):
    for k in kinds():
        for x,(y,cp,label) in zip(rows0,array(a,k,dev),strict=True):
            x['scores'].setdefault(a,{'H':(x['H'],x['H'])})[k]=(cp,y)
 return rows0
def trial():
 matrix(True)
 a=unpack_union(True)
 z=Counter(q['producer'] for q in a)
 print(z)
if __name__=='__main__':globals()[sys.argv[1]]()
