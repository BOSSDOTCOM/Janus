"""Fixed six-step physical campaign, no post-selection."""
from pathlib import Path
import time,datetime,subprocess as sp,hashlib,sys,json
assert __debug__
for line in Path('freeze.sha256').read_text().splitlines():
    h,p=line.split(' ',1)
    assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
out=Path('evidence')
stamp={}
for name,i in [('main',0),('main',1),('grid',1),('grid',0)]:
    t=time.monotonic()
    f=out/f'{name}{i}.csv'
    with f.open('xb') as o,Path(str(f)+'.log').open('xb') as err:
        sp.run([Path(f'layout{i}.exe').resolve(),name,str(7301+i)],stdout=o,stderr=err,check=True,timeout=135)
    stamp[f.name]=[datetime.datetime.now().astimezone().isoformat(),time.monotonic()-t]
    print(stamp,flush=True)
(out/'timing.json').write_text(json.dumps(stamp,indent=2))
