from pathlib import Path
import time,subprocess as sp,hashlib,json,gzip,os
os.chdir(Path(__file__).resolve().parent)
t={}
for source,label,flags in [('collect','collect',[]),('inside','inside',[]),('time','layout0',[]),('time','layout1',['-falign-functions=64','-falign-loops=32'])]:
    start=time.perf_counter()
    cmd=['clang++','-std=c++20','-O3','-march=native','-DFROZEN','-Wall','-Wextra',*flags,source+'.cpp','-o',label+'.exe']
    sp.run(cmd,check=True)
    exe=Path(label+'.exe')
    t[label]=[cmd,time.perf_counter()-start,exe.stat().st_size,hashlib.sha256(exe.read_bytes()).hexdigest()]
    if source=='time':
        asm=sp.check_output(['llvm-objdump','-d','--demangle','--no-show-raw-insn',exe])
        Path(label+'.asm.gz').write_bytes(gzip.compress(asm,mtime=0))
    print(label,t[label][1:3],flush=True)
Path('build.json').write_text(json.dumps(t,indent=2))
