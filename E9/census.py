from pathlib import Path
import subprocess as sp,sys
assert __debug__
out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
s=Path('search.h').read_text()
s=s.replace('if((flags&killer)&&killers','if((flags&killer)&&!(block&4)&&killers').replace('if(flags&history){','if((flags&history)&&!(block&8)){')
assert 'block&4' in s and 'block&8' in s
needle='events.finish(ply,d,q,initial,beta,count,startNode,stats.nodes);'
assert s.count(needle)==1
s=s.replace(needle,'''if constexpr(requires{events.record(*this,ply,d,q,initial,beta,v,startNode);})
                events.record(*this,ply,d,q,initial,beta,v,startNode);
            '''+needle)
(out/'shadow.h').write_text(s)
(out/'input.h').write_text(Path('games.h').read_text().replace('"search.h"','"shadow.h"'))
sp.run(['clang++','-I.','-I'+str(out),'-std=c++20','-O3','-march=native','census.cpp','-o','../out/e9/census.exe'],check=True)
sp.run(['../out/e9/census.exe',out],check=True,timeout=130)
