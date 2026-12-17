from pathlib import Path
import sys
root18=Path(__file__).resolve().parent
sys.path.insert(0,str(root18.parent/'E17'))
from core import *
sys.path.insert(0,str(root18))
import re,platform,math,hashlib,statistics as stats
def rd(f):return json.loads((root18/f).read_bytes())
def write18(f,v):
 p=root18/f;p.parent.mkdir(parents=True,exist_ok=True)
 x=json.dumps(v,separators=(',',':'),allow_nan=False).encode()
 if p.exists():assert p.read_bytes()==x,f
 else:
    t=p.with_suffix('.part')
    with t.open('xb') as h:h.write(x)
    t.rename(p)
def book18(key):return rd('books/'+key+'.json')['records_selected']
def loadlines(f):return [json.loads(x) for x in (root18/f).read_bytes().splitlines()]
def catalog():
 return {p.relative_to(root18).as_posix():sha(p) for p in sorted(root18.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='manifest.json'}
def lock(key):
 z=catalog()
 if key=='seal':(root18/'manifest.json').write_bytes(json.dumps(z,separators=(',',':')).encode())
 elif key=='verify':
    assert z==rd('manifest.json')
    for f in root18.glob('lock-*.json'):
        for k,v in rd(f)['hashes'].items():assert z[k]==v,k
    print('catalog pass',len(z))
 else:
    write18('lock-'+key+'.json',dict(utc=stamp(),head=sp.check_output(['git','rev-parse','HEAD'],text=True).strip(),host=platform.platform(),python=sys.version,compiler=sp.check_output(['clang++','--version'],text=True),hashes=z))
if __name__=='__main__':lock(sys.argv[1])
