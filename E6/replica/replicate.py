"""One bounded noise check in isolation. Recompile the locked harness with three environment changes."""
import sys,subprocess as sp,time,datetime,hashlib,json,gzip
from pathlib import Path
base=Path(__file__).resolve().parent.parent
out=Path(sys.argv[1]).resolve()
assert __debug__ and not out.exists()
out.mkdir(parents=True)
source=(base/'bench/trial.cpp').read_text()
for a,b in [('GetCurrentThread(),1)','GetCurrentThread(),16)'),('cpu 0 qpc','cpu 4 qpc'),('32000+nodes','256000+nodes'),('mode=="screen"&&(sp!="dev"','mode=="collect"&&(sp!="test"')]:
    assert source.count(a)==1,a
    source=source.replace(a,b)
cpp=out/'trial.cpp'
cpp.write_text(source)
cost={}
def go(p,cmd,cwd=base):
    start=time.perf_counter()
    with p.open('wb') as f,Path(str(p)+'.log').open('wb') as g:sp.run(cmd,cwd=cwd,stdout=f,stderr=g,check=True,timeout=100)
    cost[str(p.relative_to(out))]=time.perf_counter()-start
    print(p.name,cost[str(p.relative_to(out))],flush=True)
for i,flags in enumerate([['-DMARK'],[],['-DREVERSE','-falign-functions=64']]):
    exe=out/('mark.exe' if not i else f'v{i-1}.exe')
    go(out/('compile'+str(i)),['clang++','-std=c++20','-O3','-march=native','-Wall','-Wextra','-Rpass=loop-vectorize','-Ibench',*flags,cpp,'-o',exe])
    if i:
        (out/f'v{i-1}.asm.gz').write_bytes(gzip.compress(sp.check_output(['llvm-objdump','-d','--demangle','--no-show-raw-insn',exe]),mtime=0))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for month,d in [('feb',base),('mar',base/'replica')]:
    dest=out/month
    dest.mkdir()
    go(dest/'census.csv',[out/'mark.exe'],d)
    if month=='feb':assert sha(dest/'census.csv')==sha(base/'evidence/run/census.csv')
    for i in range(2):go(dest/f'verify{i}',[out/f'v{i}.exe','verify'],d)
files=[cpp,out/'v0.exe',out/'v1.exe',base/'Noise.md',base/'Lock.md',base/'replica/replicate.py',base/'bench/schedules.h',base/'bench/derived.h',base.parent/'engine/board.h',base.parent/'engine/tactical.h']
files.extend(d/'corpus'/f for d in [base,base/'replica'] for f in ['trace.txt','roots.txt','sample.txt'])
(out/'lock.txt').write_text(datetime.datetime.now().astimezone().isoformat()+'\n'+'\n'.join(sha(f)+' '+str(f) for f in files))
for month,d in [('feb',base),('mar',base/'replica')]:
    for i in range(2):go(out/month/f'layout{i}.csv',[out/f'v{i}.exe','collect'],d)
(out/'costs.json').write_text(json.dumps(cost,indent=2))
