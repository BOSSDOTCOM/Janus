"""Build and verify, or explicitly collect new trials in a new directory."""
from pathlib import Path
import csv,sys,subprocess as sp,hashlib,time,gzip,os,json,datetime,statistics as st
work=Path(__file__).resolve().parent.parent
out=Path(sys.argv[1]).resolve()
os.chdir(work)
out.mkdir(exist_ok=True,parents=True)
assert __debug__ and not any(out.glob('*.csv')) and not (out/'lock.txt').exists()
py=[sys.executable,'-B']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def stamp():return datetime.datetime.now().astimezone().isoformat()
times={}
def run(label,cmd):
    t=time.perf_counter()
    with open(out/label,'wb') as f,open(out/(label+'.log'),'wb') as e:
        result=sp.run(cmd,stdout=f,stderr=e,timeout=150)
    times[label]=time.perf_counter()-t
    if result.returncode:
        print((out/(label+'.log')).read_text()[-800:]);result.check_returncode()
    print(label,round(times[label],3),flush=True)
source='bench/trial.cpp'
flags=['clang++','-std=c++20','-O3','-march=native','-Wall','-Wextra','-Rpass=loop-vectorize']
def build(name,opts):
    exe=out/(name+'.exe')
    run('compile-'+name,flags+opts+[source,'-o',exe])
    return exe
run('derive',py+['../axiom/demand.py'])
mark=build('mark',['-DMARK'])
run('eager.csv',[mark,'eager'])
run('census.csv',[mark])
run('mutations',py+['bench/faults.py'])
if '--full' in sys.argv:
    for name,opts in [('portable',['-DCORE_PORTABLE','-march=x86-64']),('ubsan',['-O1','-fsanitize=undefined','-fsanitize-trap=all']),('asan',['-O1','-fsanitize=address'])]:
        exe=build(name,['-DMARK']+opts)
        run(name+'.csv',[exe])
        assert sha(out/(name+'.csv'))==sha(out/'census.csv')
binaries=[]
for i in range(2):
    exe=build('v'+str(i),[] if not i else ['-DREVERSE','-falign-functions=64'])
    binaries.append(exe)
    run('verify'+str(i),[exe,'verify'])
    asm=sp.check_output(['llvm-objdump','-d','--demangle','--no-show-raw-insn',exe])
    (out/f'v{i}.asm.gz').write_bytes(gzip.compress(asm,mtime=0))
source_files=['Protocol.md','bench/run.py','bench/faults.py','bench/schedules.h',source,'bench/derived.h','../engine/board.h','../engine/tactical.h','../axiom/demand.py','corpus/roots.txt','corpus/trace.txt','corpus/population.py','corpus/reference.py']
def lock(files):return stamp()+'\n'+''.join(sha(p)+' '+str(p)+'\n' for p in files)
(out/'lock.txt').write_text(lock(source_files+binaries+[out/'census.csv']))
if '--measure' in sys.argv:
    run('screen.csv',[binaries[0],'screen'])
    rows=list(csv.DictReader(open(out/'screen.csv')))
    t={m:st.median(int(r['ns'])/int(r['reps']) for r in rows if r['method']==m and int(r['block'])>=0) for m in ['eager','reuse','oracle','prefix']}
    print('opportunity, dev only',t,flush=True)
    (out/'gate.json').write_text(json.dumps(dict(t=t,vs_reuse={m:1-v/t['reuse'] for m,v in t.items()},at=stamp()),indent=2))
    for i,exe in enumerate(binaries):run(f'layout{i}.csv',[exe,'collect'])
    run('latency.csv',[binaries[0],'roots'])
(out/'costs.json').write_text(json.dumps(times,indent=2))
print('completed',stamp())
