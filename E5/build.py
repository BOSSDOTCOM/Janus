from pathlib import Path
import time,sys,subprocess as sp,hashlib,json,gzip
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(args,name,limit=240):
    t=time.perf_counter()
    with open(name,'wb') as f,open(name+'.log','wb') as g:
        p=sp.run(args,stdout=f,stderr=g,timeout=limit)
    if p.returncode:
        print(Path(name+'.log').read_text()[-1400:]);p.check_returncode()
    return time.perf_counter()-t
if __name__=='__main__':
    flags='clang++ -std=c++20 -O3 -march=native -Wall -Wextra -Rpass=loop-vectorize bench.cpp -o bench.exe'.split()
    a=run([sys.executable,'synth.py'],'synthesis.txt')
    b=run(flags,'compile.out')
    v=run(['bench.exe','check'],'checks.csv')
    asm=sp.check_output(['llvm-objdump','-d','--demangle','--no-show-raw-insn','bench.exe'])
    Path('native.asm.gz').write_bytes(gzip.compress(asm,mtime=0))
    build=dict(generator=a,compile=b,verification=v,compiler=flags,executable_bytes=Path('bench.exe').stat().st_size,binary=digest('bench.exe'))
    print(build,Path('checks.csv.log').read_text())
    Path('build.json').write_text(json.dumps(build,indent=2))
