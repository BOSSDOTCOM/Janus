from common import *
import re,runpy
sys.path.insert(0,str(base/'E8/data'))
from amend import source,legal_game
# Historical normalized root and source checks
old=runpy.run_path('E11/data/overlap.py')
ids=old['ids']
seen=set()
def keys(b):
 return {q.board_fen() for q in (b,b.mirror(),b.transform(chess.flip_horizontal),b.mirror().transform(chess.flip_horizontal))}
for t in old['roots']:
 seen.update(keys(chess.Board(t[0]+' w - - 0 1')))
families=set(); people=set()
for name in ['openings','clockbook']:
 for r in data('../E12/'+name+'.json')['records_selected']:
    seen.update(keys(chess.Board(r['fen'])))
    ids.add(r['game']);families.add(tuple(r['moves'][:6]))
for r in data('castle.json')['Janus']:seen.update(keys(board(r['path'])))
for arm,month,n in [('train','2023-03',320),('dev','2023-08',72),('test','2024-06',200),('rep','2025-05',110)]:
 pool,meta=source(month,2097152)
 items=[]
 for gid,text in sorted(pool.items()):
    names=set(re.findall(r'^\[(?:White|Black) "([^"]+)"\]',text,re.M))
    if gid in ids or names&people or len(names)!=2:continue
    path,_=legal_game(text)
    k=10+2*(int(gid[:4],16)%6) if arm!='train' else 10+int(gid[:4],16)%31
    if not path or len(path)<k+6 or tuple(path[:6]) in families:continue
    b=board(path[:k])
    v=sum(w*(len(b.pieces(i,1))-len(b.pieces(i,0))) for i,w in enumerate([0,1,3,3,5,9]) if i)
    if abs(v)>2 or b.legal_moves.count()<8 or b.is_game_over(claim_draw=True) or b.board_fen() in seen:continue
    seen.update(keys(b));ids.add(gid);families.add(tuple(path[:6]));people.update(names)
    items.append(dict(game=gid,fen=b.fen(),moves=path[:k],family=' '.join(path[:2]),material=v))
    if len(items)==n:break
 print(arm,len(items),flush=True)
 assert len(items)==n
 write(arm+'.json',dict(**meta,records_selected=items))
