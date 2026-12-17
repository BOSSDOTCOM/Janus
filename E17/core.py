from pathlib import Path
import sys
root17=Path(__file__).resolve().parent
sys.path.insert(0,str(root17.parent/'E16'))
from common16 import *
import collect
from time import perf_counter as now
sys.path.insert(0,str(root17))
def read17(k):return json.loads((root17/k).read_bytes())
def put(k,value):
 p=root17/k;p.parent.mkdir(parents=True,exist_ok=True)
 raw=json.dumps(value,separators=(',',':'),allow_nan=False).encode()
 if p.exists():assert p.read_bytes()==raw,k
 else:
    t=p.with_suffix('.part')
    with t.open('xb') as h:h.write(raw)
    t.rename(p)
def book17(a):return read17('books/'+a+'.json')['records_selected']
def player17(m):return player(m) if m in ('H','C','D','K') else root17/'bin'/(m+'.exe')
def open17(s,m):
 c=s.enter_context(Client(player17(m)));activate(c,m);c.query('startpos','depth 3');return c
def ledger(k):return [json.loads(l) for l in (root17/k).read_bytes().splitlines()]
def L(path):return str(path.relative_to(root17).as_posix())
def freeze():
 return {L(p):sha(p) for p in sorted(root17.rglob('*')) if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts}
if __name__=='__main__':
 import platform
 k=sys.argv[1]
 if k=='seal':(root17/'manifest.json').write_bytes(json.dumps(freeze(),separators=(',',':')).encode())
 elif k=='verify':
    raw=freeze();assert raw==read17('manifest.json')
    for file in root17.glob('lock-*.json'):
        for f,h in read17(file.name)['hashes'].items():assert raw[f]==h,f
    print('verified',len(raw))
 else:put('lock-'+k+'.json',dict(utc=stamp(),host=platform.platform(),python=sys.version,revision=sp.check_output(['git','rev-parse','HEAD'],text=True).strip(),compiler=sp.check_output(['clang++','--version'],text=True),hashes=freeze()))
