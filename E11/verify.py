from pathlib import Path
import subprocess as sp,sys
import build
sys.path.insert(0,'../E10/checks')
from quick import build as fixtures
out=build.out.resolve()
build.emit()
import routes
fixtures(out)
f=out/'fixture.h'
f.write_text(f.read_text().replace('memory.h','../engine/proof.h'))
s=(out/'worker.h').read_text().replace('U h=frame.hash;', 'U h=collide?0:frame.hash;')
i=s.index('    Reply prove(')
s=s[:i]+'''    Reply prove(int p,int d,int q,int a,int b,bool follow,full::Line& line){
        auto z=compute(p,d,q,a,b,follow,line);
        judge(p,a,b,trail,{z.score,line},z.backed);
        return z;
    }
'''+s[i:].replace('Reply prove(','Reply compute(')
(out/'observer.h').write_text(s)
s=Path('../E10/checks/observed.cpp').read_text().replace('mem::Worker','experiment::Subject').replace('int,25','int,22').replace('../../E7','../E7').replace('Line line;', 'if constexpr(M==8)z->cache.kept[0]=core::occ(path.back().b); Line line;')
(out/'observe.cpp').write_text(s)
def run(src,flags):
 exe=out/(Path(src).stem+'.exe')
 sp.run(['clang++','-std=c++20','-I.','-I..','-I../E10/checks','-I'+str(out),'-Wl,--stack,16777216',*flags,str(src),'-o',str(exe)],check=True)
 sp.run([str(exe)],check=True)
run(out/'observe.cpp',['-O2','-DCORE_PORTABLE'])
if '--brief' not in sys.argv:
 run('tests.cpp',['-O3','-march=native'])
 run('tests.cpp',['-O1','-DCORE_PORTABLE','-fsanitize=address,undefined','-fno-sanitize-recover=all'])
