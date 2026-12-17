"""Public prefix cache under ignored out. Records include no public usernames."""
from pathlib import Path
import sys,time,hashlib,urllib.request as web
import json
cache=Path('out/p19/sources')
exclude=json.loads(Path('E18/selection.json').read_bytes())['sources']
free=[f'{y}-{m:02}' for m in range(1,13) for y in range(2016,2026) if f'{y}-{m:02}' not in exclude]
games=['2025-05','2024-05','2023-05','2022-04','2021-10','2020-10','2019-10','2018-10']
validation=['2025-09','2023-09','2024-09']
assert set(games+validation)<=set(free)
months=[m for m in free if m not in games+validation]+[f'2026-{m:02}' for m in range(1,10)]
def source(m,n):
 p=cache/m
 if not p.exists():
    url='https://database.lichess.org/standard/lichess_db_standard_rated_'+m+'.pgn.zst'
    for j in range(4):
        try:
            with web.urlopen(web.Request(url,headers={'Range':f'bytes=0-{n-1}'}),timeout=70) as u:
                z=u.read(n);assert len(z)==n,(u.headers,len(z),n)
                print(m,u.headers.get('Content-Range'),flush=True)
            t=p.with_suffix('.tmp');t.write_bytes(z);t.rename(p)
            break
        except Exception as err:print(m,repr(err),flush=True);time.sleep(2**j)
 if p.exists():print(m,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':
 cache.mkdir(exist_ok=True,parents=True)
 for m in games+validation+months:source(m,(64 if m in months else 72 if m in games else 7)<<20)
