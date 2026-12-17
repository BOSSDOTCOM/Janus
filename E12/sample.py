"""Acquire human game prefixes, never inspect engine results."""
from pathlib import Path
import sys,json,random,re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'E8/data'))
from amend import legal_game,source,chess
from hashlib import sha256
def acquire():
 pool,meta=source("2019-02",1048576)
 ids=sorted(pool); random.Random(1201).shuffle(ids)
 seen=set();players=set();selected=[]
 for gid in ids:
    text=pool[gid]
    names=set(re.findall(r'^\[(?:White|Black) "([^"]+)"\]',text,re.M))
    if len(names)!=2 or players&names:continue
    path,_=legal_game(text)
    if not path or len(path)<24:continue
    p=10+2*(int(gid[:4],16)%5)
    b=chess.Board()
    for u in path[:p]:b.push_uci(u)
    material=sum(w*(len(b.pieces(i,1))-len(b.pieces(i,0))) for i,w in enumerate([0,1,3,3,5,9]) if i)
    if abs(material)>2 or b.legal_moves.count()<6 or b.is_game_over():continue
    identity=b.epd()
    family=' '.join(path[:6])
    if family in seen or identity in seen:continue
    seen.update([family,identity]);players.update(names)
    selected.append(dict(game=gid,moves=path[:p],fen=b.fen(),family=' '.join(path[:2]),material=material))
    if len(selected)==192:break
 assert len(selected)==192,len(selected)
 meta.update(seed=1201,records_selected=selected)
 out=Path(__file__).with_name('openings.json')
 data=json.dumps(meta,indent=1).encode()
 if out.exists():assert data==out.read_bytes()
 else:out.write_bytes(data)
 print(len(selected),sha256(data).hexdigest())
if __name__=='__main__':acquire()
