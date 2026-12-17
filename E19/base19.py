from pathlib import Path
import sys
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'E18'))
from lab18 import *
sys.path.insert(0,str(R))
from selector import gap,target,mate,cap
from arena18 import fc
cache19=base/'out/p19/sources'
def read19(file):return json.loads((R/file).read_bytes())
def book19(name):return read19('books/'+name+'.json')['records_selected']
def save19(file,v):write18(R/file,v)
def lines19(file):return loadlines(R/file)
def binary(m):return player17(m) if m=='H' else R/'bin'/(m+'.exe')
def client19(stack,m):
 c=stack.enter_context(Client(binary(m)));activate(c,m);c.query('startpos','depth 3');return c
def catalog19():
 return {p.relative_to(R).as_posix():sha(p) for p in sorted(R.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name not in ('manifest.json','Progress.md')}
def lock19(k):
 z=catalog19()
 if k=='seal':(R/'manifest.json').write_bytes(json.dumps(z,separators=(',',':')).encode())
 elif k=='verify':
    assert z==read19('manifest.json')
    for f in R.glob('lock-*.json'):
        for u,h in read19(f.name)['hashes'].items():assert z[u]==h,u
    print('pass',len(z))
 else:
    save19('lock-'+k+'.json',dict(time=stamp(),head=sp.check_output(['git','rev-parse','HEAD'],text=True).strip(),platform=platform.platform(),compiler=sp.check_output(['clang++','--version'],text=True),python=sys.version,hashes=z))
if __name__=='__main__':lock19(sys.argv[1])
