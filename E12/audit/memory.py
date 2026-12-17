"""Force every table address and tag to collide. Try the unsafe hash-only mutant."""
from pathlib import Path
import subprocess as sp,sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'lab'))
from observe import *
src=root/'engine/v01'
out=root/'out/collision12'
out.mkdir(exist_ok=True,parents=True)
(out/'uci.cpp').write_bytes((src/'uci.cpp').read_bytes())
def compile_one(bad):
 h=(src/'play.h').read_text().replace('frame.hash%cache.size()','0').replace('hash>>55','hash>>55 & 0')
 if bad:h=h.replace('int j=0;','return true;int j=0;',1)
 (out/'play.h').write_bytes(h.encode())
 exe=out/('bad.exe' if bad else 'safe.exe')
 sp.run(['clang++','-std=c++20','-DCORE_PORTABLE','-O2','-I'+str(src),out/'uci.cpp','-o',exe],check=True)
 return exe
for bad in [False,True]:
 errors=0
 with Client(compile_one(bad)) as c:
    for i in range(16):
        pos,b=sample(i)
        c.set(Entries=0)
        r=c.query(pos,'depth 4')
        c.set(Entries=1)
        try:
            z=c.query(pos,'depth 4')
            validate(b,z)
            if z['iters'][-1]['score']!=r['iters'][-1]['score']:errors+=1
        except AssertionError:
            if not bad:raise
            errors+=1
 print('forced collision, hash-only mutant',bad,'failures',errors)
 assert bool(errors)==bad
