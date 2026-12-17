"""Offline evidence audit, no physical timing trials. Run python -B E6/replay.py [--build]."""
from pathlib import Path
import subprocess as sp,hashlib,sys,tempfile,shutil
src=Path(__file__).resolve().parent.parent
assert __debug__
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if (src/'E6/archive.sha256').exists():
    for line in (src/'E6/archive.sha256').read_text().splitlines():
        h,path=line.split(' ',1)
        assert sha(src/path)==h,path
    print('package inventory passed')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'Janus'
    for name in ['E6','engine','axiom','tests','E5','E4']:
        shutil.copytree(src/name,root/name,ignore=shutil.ignore_patterns('.local','__pycache__','repeat'))
    shutil.copy2(src/'CMakeLists.txt',root)
    def go(cmd,cwd='E6',silent=False):
        print('>',cmd,flush=True)
        args=cmd.split()
        if args[0].endswith('.py'):args=[sys.executable,'-B']+args
        res=sp.run(args,cwd=root/cwd,stdout=sp.PIPE if silent else None,check=True,timeout=300)
        return res.stdout
    def same(f,g=None):
        assert sha(root/'E6'/f)==sha(src/'E6'/(g or f)),f
    go('audit.py')
    go('population.py','E6/corpus')
    go('reference.py','E6/corpus')
    go('replica/data.py replica/corpus')
    for d in ['corpus','replica/corpus']:
        for f in ['roots.txt','trace.txt']:same(d+'/'+f)
    go('../axiom/demand.py')
    same('bench/derived.h')
    go('../tests/witness.py')
    for dataset,target in [('run',''),('sensitivity/feb','feb/'),('sensitivity/mar','mar/')]:
        go('bench/analyze.py evidence/'+dataset+' reconstructed/'+(target or '.'),silent=True)
        for f in ['times.csv','counts.csv','symbols.csv']+([] if target else ['roots.csv']):
            same('reconstructed/'+target+f,'evidence/analysis/'+target+f)
    print('all timing tables exactly reproduced')
    if '--build' in sys.argv:
        go('bench/run.py scratch --full')
        same('scratch/census.csv','evidence/run/census.csv')
        go('tests/kernel_verify.py --modes native portable ubsan asan --faults','.')
        for variant,active in [('native','ON'),('portable','OFF')]:
            directory='out/'+variant
            go('cmake -S . -B '+directory+' -G Ninja -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_BUILD_TYPE=Release -DJANUS_NATIVE='+active,'.')
            go('cmake --build '+directory,'.')
            go('ctest --test-dir '+directory+' --output-on-failure','.')
    print('PASS offline E6 replay')
