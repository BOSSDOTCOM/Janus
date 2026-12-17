"""Bounded public prefix extraction. No engines. Requires Python 3.14 for zstd."""
from base19 import *
from sources import cache,months,games,validation
from hashlib import sha256
import pickle,concurrent.futures
def decompress(m):
 from compression.zstd import ZstdFile
 with ZstdFile(cache/m) as f:
    tail=b''
    try:
        while z:=f.read1(131072):
            chunks=(tail+z).split(b'[Event ')
            yield from chunks[1:-1]
            tail=b'[Event '+chunks[-1]
    except EOFError:pass
def extract(m):
 out=cache/(m+'.json')
 if out.exists():return
 for _ in range(1200):
    if (cache/m).exists():break
    time.sleep(1)
 if not (cache/m).exists():raise RuntimeError(m)
 t0=now()
 ids,people,prefix=pickle.loads((cache/'filter').read_bytes())
 q={};n=0
 for raw in decompress(m):
    n+=1
    if b'[FEN ' in raw or b'[Variant ' in raw:continue
    id0=re.search(rb'^\[Site "https?://lichess.org/([a-zA-Z0-9]{8})"\]',raw,re.M)
    if id0:
        gid=sha256(b'E5|'+id0[1]).hexdigest()
        assert gid not in q
        q[gid]=raw
 size=(14500 if m in months else 11000 if m in games else 260)
 stats=Counter();good=[];seen=set()
 for g in sorted(q):
    raw=q[g];isgame=m in games
    if g in ids:stats['id']+=1;continue
    people0=sorted({sha256(i).hexdigest() for i in re.findall(rb'^\[(?:White|Black) "([^"]+)"\]',raw,re.M)})
    if len(people0)!=2 or people.intersection(people0):stats['players']+=1;continue
    k=10+2*(int(g[:4],16)%6) if isgame else 12+int(g[:4],16)%55
    header,_,moves=raw.decode().replace('\r','').partition('\n\n')
    if moves.count('. ')<k//2:stats['short']+=1;continue
    clean=re.sub(r'\{[^{}]*\}|;[^\n]*|\$\d+',' ',moves)
    result=re.search(r'^\[Result "(1-0|0-1|1/2-1/2)"\]',header,re.M)
    tokens=[a for v in re.sub(r'\d+\.(?:\.\.)?',' ',clean).split() if (a:=v.rstrip('!?'))]
    if not result or any(l in clean for l in '{}()') or len(tokens)<k+7 or tokens[-1]!=result[1]:stats['game']+=1;continue
    if tuple(tokens[:6]) in prefix or tuple(tokens[:10]) in seen:stats['prefix']+=1;continue
    b=chess.Board();path=[]
    try:
        for token in tokens[:-1]:
            u=b.push_san(token)
            if not u:raise ValueError
            path.append(u.uci())
            if len(path)==k:r=b.copy()
    except ValueError:stats['illegal']+=1;continue
    if r.legal_moves.count()<8 or r.is_game_over(claim_draw=True):stats['terminal']+=1;continue
    v=sum((len(r.pieces(i,True))-len(r.pieces(i,False)))*w for i,w in enumerate([0,1,3,3,5,9]) if i)
    if abs(v)>(2 if isgame else 6):stats['material']+=1;continue
    rating=[int(x) for x in re.findall(r'^\[(?:White|Black)Elo "(\d+)"\]',header,re.M)]
    seen.add(tuple(tokens[:10]));people.update(people0)
    p=path[:k]
    good.append(dict(game=g,players=people0,month=m,elo=sum(rating)//2 if len(rating)==2 else 0,material=v,family=' '.join(p[:2]),moves=p,fen=r.fen()))
    if len(good)==size:break
 meta=dict(month=m,url='https://database.lichess.org/standard/lichess_db_standard_rated_'+m+'.pgn.zst',bytes=(cache/m).stat().st_size,sha256=sha(cache/m),records=n,parsed=len(q),reject=stats,yielded=len(good))
 tmp=out.with_suffix('.tmp')
 tmp.write_bytes(json.dumps(dict(meta=meta,rows=good),separators=(',',':')).encode())
 tmp.rename(out)
 print(m,len(good),round(now()-t0,2),stats,flush=True)
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(3) as pool:list(pool.map(extract,sys.argv[1:] or games+validation+months))
