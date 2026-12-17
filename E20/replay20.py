"""Read the recorded tournament afresh via python-chess, manager ledger and E12 C++."""
from util20 import *
import chess.pgn,re,itertools
from formats import model
from functools import lru_cache
@lru_cache(maxsize=16)
def starts(f):return obj(root/f)['records_selected']
@lru_cache(maxsize=256)
def checksha(path):return sha(path)
def samefile(name,p):
 return name.lower().replace('\\','/').endswith('/'+Path(p).as_posix().lower())
def identity(cfg,l,meta,players):
 assert meta['config']==cfg and cfg['pins']==meta['hashes']
 assert cfg['cpus']==str(2+2*l) and cfg['concurrency']==1
 assert cfg['limits']==['tc=0.5+0.006']
 assert cfg['models']==players
 assert cfg['manager']==FC.relative_to(root).as_posix()
 for f,q in cfg['pins'].items():
    if Path(f).exists():assert checksha(f)==q
    else:assert q==obj('anchor.json')['pins'][f] and f==str(FC.relative_to(root))
 for i,(a,b) in enumerate(zip(cfg['players'],players,strict=True)):
    assert a['name']==['Janus','Control'][i] and b['exe']==checksha(a['cmd'])
    if b['kind']=='H':
        assert root/a['cmd']==H and a['args']==['option.Model=15']
    else:
        assert b['sha']==checksha(b['file'])
        assert model(b['file']).id==b['digest']
        param,=a['args']
        s,tag=param.rsplit(' ',1)
        assert s.startswith('args=') and tag==b['digest'] and samefile(s[5:],b['file'])
def invocation(cfg,d,flip):
 args=obj(d/'args.json')
 assert samefile(args[0],cfg['manager'])
 j=1
 for side in cfg['players'][::-1 if flip else 1]:
    assert args[j]=='-engine' and args[j+1].startswith('cmd=') and samefile(args[j+1][4:],side['cmd'])
    assert args[j+2:j+4]==['name='+side['name'],*side['args']]
    j+=4
 assert args[j:]==['-each',cfg['limits'][0],'-openings','file=book.pgn','format=pgn','order=sequential','-games','2','-rounds','10','-repeat','-concurrency','1','-srand',str(cfg['seed']),'-pgnout','file=games.pgn','notation=san','nodes=true','timeleft=true','latency=true','-recover','-use-affinity',cfg['cpus']]
def legal(game,row,end):
 assert game is not None and not game.errors and 'SetUp' not in game.headers
 h=game.headers
 assert h['TimeControl']=='0.5+0.006'
 moves=[]
 history=game.board()
 n=len(row['moves'])
 left=[506,506];tags=[Counter(),Counter()];clock=[]
 z=0
 for i,node in enumerate(game.mainline()):
    u=node.move
    assert u in history.legal_moves
    history.push(u);moves.append(u.uci())
    if i<n:
        assert node.comment=='book' and moves[i]==row['moves'][i]
        continue
    assert node.comment!='book'
    k=i%2
    flag=re.search(r'([\d.]+)s, tl=(-?[\d.]+)s, latency=([\d.]+)s, n=(\d+)',node.comment)
    assert flag,node.comment
    dt,r,lat=[round(1000*float(f)) for f in flag.groups()[:3]]
    nodes=int(flag[4])
    depth=re.search(r'/(\d+) ',node.comment)
    err=r+dt-6-left[k];left[k]=r
    if abs(err)>2:clock.append([i,err])
    tags[k].update(dict(n=1,time=dt,node=nodes,depth=int(depth[1]) if depth else 0,missing=int(not depth),lat=lat))
    z+=1
 assert int(h['PlyCount'])==len(moves) and moves[:n]==row['moves'] and z==len(moves)-n
 timeout='time' in end.lower()
 if not timeout:
    claim=history.result(claim_draw=True)
    assert h['Result']==claim,(end,history.fen(),claim)
 w=h['White']=='Janus'
 result='*' if timeout else h['Result']
 points={'1-0':1,'0-1':0,'1/2-1/2':.5}[h['Result']]
 return dict(white=w,point=points if w else 1-points,reason=end,timeLoss=timeout,plies=len(moves),incidence=clock,metrics=tags if w else tags[::-1]),result+' '+' '.join(moves)
def block(args):
 folder,w,l=args
 key=w['tag']+'-'+str(l)
 path=R/folder/'games'/key
 cfg=obj(R/folder/'config'/(key+'.json'));run=obj(path/'run.json')
 receipt=obj(path/'checked.json')
 identity(cfg,l,run,w['players'])
 rows=starts(cfg['book'])
 order=list(range(*cfg['slice']))
 random.Random(cfg['seed']).shuffle(order)
 assert order==run['order'] and len(order)%10==0
 out=[];legalGames=[];notes=[]
 for j in range(0,len(order),10):
    d=path/f'b{j:03}';flip=cfg['reverse']^(j//10%2==1)
    invocation(cfg,d,flip)
    assert receipt['bundles'][j//10]==[sha(d/x) for x in ['book.pgn','args.json','manager.log','games.pgn']]
    assert (d/'done').read_text()==sha(d/'games.pgn')
    text=(d/'manager.log').read_text(errors='replace')
    notes.extend(line for line in text.splitlines() if re.search(r'warning|error|crash|disconnect|stall|illegal|timeout',line,re.I))
    reports=re.findall(r'^Finished game (\d+) \((\w+) vs (\w+)\): (\S+) \{(.*?)\}',text,re.M)
    assert len(reports)==20
    with (d/'book.pgn').open() as f:
        for t in range(10):
            a=chess.pgn.read_game(f)
            assert not a.errors and rows[order[j+t]]['moves']==[m.uci() for m in a.mainline_moves()]
        assert chess.pgn.read_game(f) is None
    with (d/'games.pgn').open(encoding='utf-8') as f:
        for i,(num,first,second,result,why) in enumerate(reports):
            assert i+1==int(num) and not re.search(r'crash|illegal|disconnect|stall|abandon',why,re.I)
            g=chess.pgn.read_game(f)
            who=(i+int(flip))%2
            for color,p in zip(['White','Black'],[who,1-who]):
                assert g.headers[color]==cfg['players'][p]['name']
                assert g.headers['Engine'+color+'Author'].split()[-1]==(w['players'][p]['digest'] or 'Janus')
            assert [first,second,result]==[g.headers[k] for k in ['White','Black','Result']]
            k=order[j+i//2]
            info,fresh=legal(g,rows[k],why)
            legalGames.append(fresh)
            info.update(tag=key,fit=w['fit'],contrast=w['contrast'],index=k,wave=w['wave'],lane=l,first=not flip,month=rows[k]['month'],family=rows[k]['family'],slot=2*j+i)
            out.append(info)
        assert chess.pgn.read_game(f) is None
 return out,legalGames,notes
def read(folder,workers=4):
 import concurrent.futures as cf
 tasks=[(folder,w,l) for w in obj(R/folder/'schedule.json') for l in range(5)]
 out=[];target=[];messages=[]
 with cf.ProcessPoolExecutor(workers) as pool:
    for t,(q,g,notes) in enumerate(pool.map(block,tasks)):
        out+=q;target+=g;messages+=notes
        if t%50==49:print('replay',t+1,len(tasks),flush=True)
 assert len(out)==len(target) and len(set((q['tag'],q['slot']) for q in out))==len(out)
 exe=O/'independent.exe'
 build('E12/audit/games.cpp',exe,portable=True)
 ans=sp.check_output([exe],input='\n'.join(target)+'\n',text=True).strip()
 print(ans,flush=True)
 assert ans==f"independent rules games {len(out)} legal plies {sum(q['plies'] for q in out)}"
 summary=dict(games=len(out),legal=ans,flags=Counter(messages),ends=Counter(q['reason'] for q in out),clocks=sum(len(q['incidence']) for q in out),tags=sum(v['n'] for q in out for v in q['metrics']),timeout=sum(q['timeLoss'] for q in out))
 print(summary['games'],summary['clocks'],summary['timeout'],len(messages),flush=True)
 put('checks/'+folder+'-replay.json',summary)
 put('checks/'+folder+'-ledger.json',out)
 return out
if __name__=='__main__':read(sys.argv[1])
