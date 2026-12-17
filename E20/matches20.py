"""Balanced five-lane tournament adapter. Scores remain closed until receipt set complete."""
from collection import *
import re,io,chess.pgn
from formats import model
def rel(f):return Path(f).relative_to(root).as_posix()
def seat(m,p,name):
 if m=='H':return dict(name=name,cmd=rel(H),args=['option.Model=15']),dict(kind=m,file='',digest='',sha='',exe=sha(H))
 exe,jn=p;ident=model(jn).id
 return dict(name=name,cmd=rel(exe),args=['args='+str(jn)+' '+ident]),dict(kind=m,file=rel(jn),digest=ident,sha=sha(jn),exe=sha(exe))
def convert(a):
 starts=[]
 for z in records(a):
    k,=z.pop('indices')
    z['moves']=p=z['moves'][:k]
    b=board(p)
    assert b.is_valid() and b.legal_moves.count()>=8 and not b.is_game_over(claim_draw=True)
    starts.append(dict(z,fen=b.fen(),family=' '.join(p[:2])))
 put('books/'+a+'.json',dict(records_selected=starts))
def schedule(folder,waves,book,seed,count):
 # One wave has five lanes. Each block is one 10-pair laboratory batch.
 q=R/folder
 index=[]
 for j,(tag,fit,k,op1,op2,start) in enumerate(waves):
    players=[];models=[]
    for (m,p),n in zip([op1,op2],['Janus','Control']):
        a,b=seat(m,p,n);players.append(a);models.append(b)
    f=R/'books'/(book+'.json')
    pins={str(Path(u)):sha(u) for u in [rel(FC),rel(f)]+[a['cmd'] for a in players]}
    row=dict(tag=tag,fit=fit,contrast=k,players=models,start=start,wave=j)
    index.append(row)
    for lane in range(5):
        offset=start+lane*count
        cfg=dict(manager=rel(FC),players=players,models=models,book=rel(f),cpus=str(2*lane+2),seed=seed+5*j+lane,slice=[offset,offset+count],reverse=bool((j+lane)%2),concurrency=1,limits=['tc=0.5+0.006'],pins=pins)
        put(q/f'config/{tag}-{lane}.json',cfg)
 put(q/'schedule.json',index)
def identity(cfg):
 for m,a in zip(cfg['models'],cfg['players']):
    assert sha(a['cmd'])==m['exe']
    if m['file']:
        assert sha(m['file'])==m['sha']
        assert model(m['file']).id==m['digest']
        assert a['args']==['args='+str(root/m['file'])+' '+m['digest']]
    else:assert a['args']==['option.Model=15'] and a['cmd']==rel(H)
def headers(d):
 p=d/'games.pgn'
 assert sha(p)==(d/'done').read_text()
 with p.open(encoding='utf-8') as f:
    while (v:=chess.pgn.read_headers(f)) is not None:yield v
def inspect(cfg,d):
 assert obj(d/'run.json')['config']==cfg
 n=cfg['slice'][1]-cfg['slice'][0]
 bundles=[]
 for offset in range(0,n,10):
    p=d/f'b{offset:03}';games=list(headers(p))
    assert len(games)==2*min(n-offset,10)
    names=['Janus','Control']
    lines=(p/'manager.log').read_text(errors='replace')
    pairs=re.findall(r'^Finished game (\d+) \((\w+) vs (\w+)\): (\S+) \{(.*?)\}',lines,re.M)
    assert len(pairs)==len(games) and 'Finished match' in lines
    for i,g in enumerate(games):
        a=(int(cfg['reverse'])+(offset//10)+i)%2
        assert g['White']==names[a] and g['Black']==names[1-a]
        for h,m in zip(['White','Black'],[a,1-a]):
            assert g['Engine'+h+'Name']=='Janus 0.1'
            assert g['Engine'+h+'Author'].split()[-1]==(cfg['models'][m]['digest'] or 'Janus')
        assert g['Result'] in ['1-0','0-1','1/2-1/2'] and pairs[i][:4]==(str(i+1),g['White'],g['Black'],g['Result'])
        assert not any(t in pairs[i][4].lower() for t in ['crash','illegal','stall','disconnect','error'])
    bundles.append([sha(p/x) for x in ['book.pgn','args.json','manager.log','games.pgn']])
 return bundles
def lane(folder,tag,l):
 d=R/folder;id=f'{tag}-{l}'
 cfg=obj(d/f'config/{id}.json')
 identity(cfg)
 path=d/'games'/id
 if (path/'checked.json').exists():
    assert obj(path/'checked.json')['bundles']==inspect(cfg,path)
    return
 t=clock();start=utc()
 # match.run independently detects completed batches and refuses partial PGNs.
 match.run(cfg,path)
 bundles=inspect(cfg,path)
 put(path/'checked.json',dict(start=start,end=utc(),seconds=clock()-t,bundles=bundles))
def run(folder):
 q=R/folder
 t=clock()
 a=obj(q/'schedule.json')
 print('begin',utc(),folder,os.getpid(),len(a),flush=True)
 pinned()
 for j,row in enumerate(a):
    tag=row['tag']
    start=clock()
    procs=[sp.Popen([sys.executable,'-B',__file__,'lane',folder,tag,str(l)],stdout=sp.DEVNULL) for l in range(5)]
    rc=[p.wait() for p in procs]
    assert not any(rc),(tag,rc)
    print(utc(),j+1,len(a),tag,'verified',round(clock()-start,2),'elapsed',round(clock()-t,2),flush=True)
 print('complete',utc(),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='lane':lane(*sys.argv[2:])
 if sys.argv[1]=='run':run(sys.argv[2])
