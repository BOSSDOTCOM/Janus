import sys,subprocess as sp,hashlib,time,json,gzip,concurrent.futures as cf
from pathlib import Path
assert __debug__
out=Path('../out/e10')
out.mkdir(exist_ok=True,parents=True)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def build(n):
 cmd=['clang++','-std=c++20','-march=native','-O3','-Wl,--stack,8388608']
 if n!='lab':cmd+=['-DFAST10']
 if n=='t1':cmd+=['-falign-functions=64','-falign-loops=32']
 exe=out/(n+'.exe')
 cmd+=['lab.cpp','-o',str(exe)]
 s=time.perf_counter()
 sp.run(cmd,check=True)
 wall=time.perf_counter()-s
 (out/(n+'.gz')).write_bytes(gzip.compress(sp.check_output(['llvm-objdump','-d','--demangle','--no-show-raw-insn',exe]),mtime=0))
 print(n,round(wall,2),flush=True)
 return n,[cmd,exe.stat().st_size,digest(exe),wall]
if __name__=='__main__':
 sp.run([sys.executable,'-B','make.py'],check=True)
 with cf.ThreadPoolExecutor(3) as pool:data=dict(pool.map(build,['lab','t0','t1']))
 (out/'build.json').write_text(json.dumps(data,indent=1))
