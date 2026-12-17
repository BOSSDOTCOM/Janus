from common16 import *
from prefix import key as sym
import runpy,re
from hashlib import sha256
def digest(b):return sha256(repr(sym(b)).encode()).digest()[:16]
def keys(path):
 b=chess.Board();a=[]
 for i,u in enumerate(path):
    b.push_uci(u)
    if i>=9:a.append(digest(b))
 return a
def history():
 prior=runpy.run_path('E11/data/overlap.py')
 ids=prior['ids'];roots={digest(chess.Board(x[0]+' w - - 0 1')) for x in prior['roots']}
 people=set();paths=set();past=set()
 for (folder,arms) in [(base/'E12',['openings','clockbook']),(home,'train dev test rep'.split()),(root14,'pilot main second'.split()),(here/'data',sorted(p.stem for p in (here/'data').glob('*.json')))]:
    for k in arms:
        for x in json.load(open(folder/(k+'.json')))['records_selected']:
            ids.add(x['game']);people.update(x.get('players',[]));paths.add(tuple(x['moves'][:6]))
            series=keys(x['moves'])
            roots.add(digest(chess.Board(x['fen'])));past.update(series[:-1])
 for z in data('castle.json')['Janus']:roots.add(digest(board(z['path'])))
 return ids,roots,people,paths,past
arms={'dev':('2021-08',120),'policy':('2021-11',1220),'val':('2023-04',135),
 'a':('2022-09',1250),'b':('2024-07',1250),'c':('2025-10',1250),
 'test':('2023-02',160),'repeat':('2025-03',160),'match':('2024-11',1350),'slow':('2025-09',120)}
def prepare():
 sys.path.insert(0,str(base/'E8/data'))
 from amend import source,legal_game
 ids,roots,people,paths,past=history()
 for a,(mo,n) in arms.items():
    out=[];reasons=Counter();reject=[];isgame=a in ['match','slow']
    pool,meta=source(mo,4194304)
    for gid,t in sorted(pool.items()):
        players=sorted(sha256(u.encode()).hexdigest() for u in set(re.findall(r'^\[(?:White|Black) "([^"]+)"\]',t,re.M)))
        k=10+2*(int(gid[:4],16)%6) if isgame else 12+int(gid[:4],16)%55
        def skip(reason):
            reasons[reason]+=1;reject.append([gid,reason])
        if len(players)!=2 or people.intersection(players) or gid in ids:skip('id');continue
        if t.count('. ')<k//2:skip('short');continue
        path,_=legal_game(t)
        if not path or len(path)<k+6:skip('game');continue
        p=path[:k];prefix=tuple(p[:6])
        if prefix in paths:skip('prefix');continue
        b=board(p)
        if b.legal_moves.count()<8 or b.is_game_over(claim_draw=True):skip('terminal');continue
        v=sum((len(b.pieces(j,True))-len(b.pieces(j,False)))*w for j,w in enumerate([0,1,3,3,5,9]) if j)
        if abs(v)>(2 if isgame else 6):skip('imbalance');continue
        seq=keys(p)
        if seq[-1] in past or roots.intersection(seq):skip('transposition');continue
        past.update(seq[:-1]);roots.add(seq[-1]);people.update(players);paths.add(prefix);ids.add(gid)
        out.append(dict(moves=p,game=gid,players=players,fen=b.fen(),family=' '.join(p[:2]),material=v))
        if len(out)==n:break
    print(a,len(out),reasons,flush=True);assert len(out)==n
    random.Random(161119).shuffle(out)
    save('books/'+a+'.json',dict(month=mo,source=meta,records_selected=out,rejected=reject))
if __name__=='__main__':prepare()
