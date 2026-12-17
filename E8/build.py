from pathlib import Path
import subprocess as sp,hashlib,time,gzip,json
assert __debug__
out=Path('../out');out.mkdir(exist_ok=True)
for f in ['extend.py','../axiom/robust.py','../axiom/admit.py','second.py']:sp.run(['python','-B',f],check=True)
records={}
for name,source,extra in [('anchors','anchors',[]),('collect8','collect',[]),('second','second',[]),('time0','time',[]),('time1','time',['-falign-functions=64','-falign-loops=32'])]:
    t=time.perf_counter();exe=out/(name+'.exe')
    cmd=['clang++','-std=c++20','-O3','-march=native','-Wall','-Wextra',*extra,source+'.cpp','-o',str(exe)]
    sp.run(cmd,check=True)
    records[name]=[cmd,time.perf_counter()-t,exe.stat().st_size,hashlib.sha256(exe.read_bytes()).hexdigest()]
    if name.startswith('time'):
        asm=sp.check_output(['llvm-objdump','-d','--demangle','--no-show-raw-insn',exe])
        Path(name+'.asm.gz').write_bytes(gzip.compress(asm,mtime=0))
    print(name,records[name][1:3],flush=True)
Path('build.json').write_text(json.dumps(records,indent=2))
