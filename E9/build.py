import subprocess as sp,sys,time,hashlib,json,gzip
from pathlib import Path
assert __debug__
out=Path('../out/e9');out.mkdir(parents=True,exist_ok=True)
for f in ['../axiom/questions.py','make.py']:sp.run([sys.executable,'-B',f],check=True)
sys.path.insert(0,'../engine')
from guarded import generate
generate()
compact=Path('../out/guarded/search.h').read_text().replace('namespace janus::full','namespace janus::compact')
(out/'compact.h').write_text(compact)
s=Path('../E8/time.cpp').read_text().replace('secondrun.h','run.h').replace('using namespace e8;', '''#include "../out/e9/compact.h"
using namespace e8;''')
s=s.replace('    int chunks=', '''    vector<janus::compact::Path> base(n);
    for(int i=0;i<n;i++)for(auto& x:games[i].path)base[i].push_back({x.b,x.hash});
    int chunks=''')
s=s.replace('                auto result=run', '''                if(m==200){
                    janus::compact::Search job(base[seq[block*size+j]]);
                    for(int t=1;t<=d-2;t++)job.search(t);
                    auto z=job.search(d);
                    score+=z.value;count+=job.stats.nodes;k+=z.line.length?z.line.moves[0]:-1;
                    continue;
                }
                auto result=run''')
Path('time.cpp').write_text(s)
info={}
for name in ['collect','time0','time1']:
 t=time.perf_counter()
 exe=out/(name+'.exe')
 cmd=['clang++','-std=c++20','-march=native','-O3','-I../engine','-Wall','-Wextra']
 if name.startswith('time'):cmd+=['-DE9_FAST']
 if name=='time1':cmd+=['-falign-functions=64','-falign-loops=32']
 cmd+=[name.rstrip('01')+'.cpp','-o',str(exe)]
 sp.run(cmd,check=True)
 info[name]=[cmd,exe.stat().st_size,hashlib.sha256(exe.read_bytes()).hexdigest(),time.perf_counter()-t]
 if name.startswith('time'):
    (out/(name+'.gz')).write_bytes(gzip.compress(sp.check_output(['llvm-objdump','-d','--demangle','--no-show-raw-insn',exe]),mtime=0))
 print(name,info[name][-1],flush=True)
(out/'build.json').write_text(json.dumps(info,indent=2))
