from base19 import *
from sources import months,games,validation,cache
from sample17 import keys
import functools,concurrent.futures
chess.flip_horizontal=functools.lru_cache(24000)(chess.flip_horizontal)
chess.flip_vertical=functools.lru_cache(24000)(chess.flip_vertical)
def indexes(m):
 f=cache/(m+'.idx')
 if f.exists():return
 t=now()
 src=cache/(m+'.json')
 for _ in range(1800):
    if src.exists():break
    time.sleep(1)
 rows=json.loads(src.read_bytes())['rows']
 tmp=f.with_suffix('.part')
 with tmp.open('wb') as out:
    for z in rows:
        s=b''.join(keys(z['moves']))
        assert len(s)==16*(len(z['moves'])-9)
        out.write(s)
 tmp.rename(f);print(m,len(rows),now()-t,flush=True)
if __name__=='__main__':
 with concurrent.futures.ProcessPoolExecutor(2) as q:list(q.map(indexes,games+validation+months))
