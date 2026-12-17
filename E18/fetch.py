"""Public prefix cache under ignored out. Records include no public usernames."""
from pathlib import Path
import sys,time,hashlib,urllib.request as web
cache=Path('out/sources18')
months=[f'{y}-{m:02}' for m in (1,3,7,11) for y in range(2022,2026)]
extra=[f'{y}-{m:02}' for m in (2,4,8,12) for y in range(2018,2022)]+['2022-06','2023-04','2024-10','2025-06']
months+=extra
months += [f'{y}-{m:02}' for y in (2017,2018,2019,2020,2021) for m in (1,3,5,7,9,11)]
games=['2024-06','2025-02']
validation=['2021-06','2025-10']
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
 for m in games+validation+months:source(m,(48 if m in months else 26 if m in games else 5)<<20)
