"""After the evidence lock. Audit decisions, never start a tournament or consult a teacher.
Use 'audit' for the missing-only check, 'rebuild' to repeat every check in a clean export.
A digest of each deterministic response contains the full completed lines but never wall times.
"""
from contexts import *
import chess.pgn, re, concurrent.futures as cf
from decimal import Decimal
from itertools import islice

place=R/'verification'/'witness'
def get_programs():
    p={'Neural':diagnosticpath(0),'H':O/'onlyH/native.exe','Additive':binary('Additive',True)}
    assert sha(p['H'])==obj('anchor.json')['builds']['native']
    assert sha(p['Additive'])==obj('players/builds.json')['targets'][p['Additive'].name]['sha']
    return p
def open_player(stack,prog,a,k):
    if k=='H':return stack.enter_context(Client(prog[k]))
    m=file(a,k)
    assert sha(m)==obj(m.parent/'done.json')['sha']
    return stack.enter_context(NeuralClient(prog[k],m))
def parse(comment):
    m=re.match(r'^([+M\d\-.]*)/(\d+) [\d.]+s, tl=-?[\d.]+s, latency=-?[\d.]+s, n=(\d+)',comment)
    assert m,comment
    s,depth,n=m.groups()
    if not s:
        assert int(depth)==int(n)==0
        return 0,'none',0,0
    if 'M' in s:
        # The controller writes plies of forced mate, UCI reports signed moves.
        assert re.fullmatch(r'[+-]M[1-9]\d*',s)
        k=int(s[2:])
        assert (s[0]=='+')==bool(k%2)
        return int(depth),'mate',(k+1)//2*(1 if k%2 else -1),int(n)
    v=Decimal(s)*100
    assert v==int(v)
    return int(depth),'cp',int(v),int(n)
def get(c,path,d):
    z=c.query(position(path),'depth '+str(d) if d else 'nodes 1')
    if not z['iters']:return (0,'none',0,0),z
    assert [r['d'] for r in z['iters']]==list(range(1,len(z['iters'])+1))
    r=z['iters'][-1]
    assert r['pv'][0]==z['move']
    return tuple(r[k] for k in ('d','kind','score','n')),z

def page(source,qs,start,players,ident,fit):
    total=Counter()
    bad=[]
    rows=[]
    with source.open(encoding='utf8') as f:
        for i,q in enumerate(qs):
            assert q['slot']%20==i and q['fit']==fit
            g=chess.pgn.read_game(f)
            assert g and not g.errors
            order=['Neural',q['contrast']]
            assert (g.headers['White']=='Janus')==q['white']
            if not q['white']:order.reverse()
            for k,side in zip(order,['White','Black']):
                assert g.headers['Engine'+side+'Author'].split()[-1]==ident[k]
                players[k].send('ucinewgame')
                assert players[k].ready()==['readyok']
            path=[]
            supplied=start[q['index']]['moves']
            digest=hashlib.sha256()
            fst=[]
            for j,child in enumerate(g.mainline()):
                u=child.move.uci()
                if j<len(supplied):
                    assert u==supplied[j] and child.comment=='book'
                else:
                    k=order[j%2]
                    wanted=parse(child.comment)
                    got,z=get(players[k],path,wanted[0])
                    if got!=wanted or u!=z['move']:
                        bad.append(dict(tag=q['tag'],slot=q['slot'],ply=j+1,fit=fit,kind=k,path=path[:],wanted=[u,*wanted,child.comment],got=sig(z)))
                    digest.update(enc([k,u,sig(z)]))
                    it=z['iters']
                    changes=sum(a['pv'][0]!=b['pv'][0] for a,b in zip(it,it[1:]))
                    if j<len(supplied)+2:
                        fst.append([k,u,list(got),changes])
                    total.update({'moves':1,'nodes':wanted[-1],'fallback':int(wanted[0]==0),
                                  'mate':int(wanted[1]=='mate'),'depth':wanted[0],
                                  'switches':changes,'moved:'+k:1,'changed:'+k:int(bool(changes)),
                                  'nodes:'+k:wanted[-1]})
                path.append(u)
            assert len(path)==q['plies']
            rows.append([q['index'],q['slot'],digest.hexdigest(),fst])
        assert chess.pgn.read_game(f) is None
    return dict(fit=fit,source=sha(source),model=ident,totals=total,games=rows,differences=bad)
def batches(lane):
    ledger=obj('checks/protected-ledger.json')
    assert len(ledger)==19200
    for wave in range(96):
        for off in [0,20]:
            j=wave*200+lane*40+off
            rows=ledger[j:j+20]
            tag='r%03d-%d'%(wave,lane)
            assert len(rows)==20 and all(q['tag']==tag and q['slot']==off+i for i,q in enumerate(rows))
            key=tag+('a' if off==0 else 'b')
            yield rows,R/'protected/games'/tag/('b%03d'%(off//2))/'games.pgn',place/(key+'.json')
def worker(args):
    lane,force=args
    pin(2+2*lane)
    pg=get_programs()
    start=obj('books/games.json')['records_selected']
    t=clock()
    stack=ExitStack()
    prev=None
    paid=0
    with stack:
        for num,(qs,source,dest) in enumerate(batches(lane)):
            if dest.exists() and not force:
                q=obj(dest)
                assert q['source']==sha(source) and len(q['games'])==len(qs)
                continue
            a=qs[0]['fit'];vs=qs[0]['contrast']
            if prev!=(a,vs):
                stack.close()
                who={k:open_player(stack,pg,a,k) for k in ['Neural',vs]}
                ident={k:'Janus' if k=='H' else v.model.id for k,v in who.items()}
                prev=(a,vs)
            r=page(source,qs,start,who,ident,a)
            put(dest,r)
            paid+=r['totals']['moves']
            print(utc(),dest.stem,paid,'decisions, differences',len(r['differences']),'elapsed',round(clock()-t,3),flush=True)
    return lane,paid,round(clock()-t,3)
def check():
    programs={k:sha(p) for k,p in get_programs().items()}
    book=set()
    errors=[]
    total=Counter()
    for lane in range(5):
        for qs,source,dest in batches(lane):
            r=obj(dest)
            assert r['source']==sha(source) and r['fit']==qs[0]['fit']
            assert len(r['games'])==20
            assert r['totals']['moves']==sum(v['n'] for q in qs for v in q['metrics'])
            assert r['totals']['nodes']==sum(v['node'] for q in qs for v in q['metrics'])
            assert r['totals']['depth']==sum(v['depth'] for q in qs for v in q['metrics'])
            for (idx,s,digest,fst),q in zip(r['games'],qs,strict=True):
                assert idx==q['index'] and s==q['slot'] and len(digest)==64 and len(fst)==2
                book.add((idx,q['white'],q['contrast']))
            total.update(r['totals'])
            errors.extend(r['differences'])
    assert len(book)==19200 and total['moves']==2100497 and total['nodes']==135700948943
    put('verification/witness.json',dict(programs=programs,games=len(book),totals=total,differences=errors))
    print('complete',len(book),total,'differences',len(errors),flush=True)
    if errors:raise ValueError('investigate discrepancies before interpretation')
def sensitivity():
    # A real negative control. A different neural fit and frozen H without its option.
    pin(0)
    pg=get_programs()
    rows=obj('books/games.json')['records_selected']
    audit={}
    with ExitStack() as x:
        for name,a,k in [('rightN','f00','Neural'),('wrongN','f01','Neural'),('rightH','f00','H'),('default','f00','H')]:
            c=open_player(x,pg,a,k) if name!='default' else x.enter_context(Client(H))
            audit[name]=[]
            for row in rows[:24]:
                answer,z=get(c,row['moves'],4)
                audit[name].append([z['move'],*answer])
    for p,q in [('rightN','wrongN'),('rightH','default')]:
        n=sum(a!=b for a,b in zip(audit[p],audit[q]))
        print('mismatched',p,q,n,flush=True)
        assert n>0
    put('verification/witness-mutations.json',audit)
def run():
    assert __debug__ and (R/'lock-evidence.json').is_file()
    assert sys.argv[1:] in (['audit'],['rebuild'],['check'],['sensitivity'])
    job=sys.argv[1]
    if job not in ('check','sensitivity'):
        t=clock()
        print('START',job,utc(),flush=True)
        with cf.ProcessPoolExecutor(5) as p:
            times=list(p.map(worker,[(i,job=='rebuild') for i in range(5)]))
        print('occupied',times,round(clock()-t,3),flush=True)
    if job!='sensitivity':check()
    sensitivity()
if __name__=='__main__':run()
