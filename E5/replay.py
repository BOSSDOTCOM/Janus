"""Read-only package audit. Rebuilds operate exclusively in a disposable directory."""
import sys,hashlib,tempfile,shutil,subprocess as sp
from pathlib import Path
assert __debug__
base=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for line in (base/'archive.sha256').read_text().splitlines():
    h,n=line.split(' ',1)
    assert digest(base/n)==h,n
print('archive OK',flush=True)
py=[sys.executable,'-B']
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)/'E5'
    shutil.copytree(base,d,ignore=shutil.ignore_patterns('__pycache__'))
    for f in ['test.csv','chess/candidate.csv','chess/chess-1.11.2/chess/__init__.py']:
        dst=d.parent/'E4'/f
        dst.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(base.parent/'E4'/f,dst)
    def go(cmd,sub='.'):
        print('>',cmd,flush=True)
        args=py+[cmd] if cmd.endswith('.py') else cmd.split()
        if (d/sub/args[0]).is_file() and args[0].endswith('.exe'):
            args[0]=str((d/sub/args[0]).resolve())
        sp.run(args,cwd=d/sub,check=True,timeout=300)
    def same(names):
        for n in names.split():assert digest(base/n)==digest(d/n),n
        print('identical',names,flush=True)
    for s in ['history','analyze','review_results','review_correctness','review_transfer']:go(s+'.py')
    same('cells.csv pairs.csv totals.csv noise.csv')
    census=sp.check_output(py+['demand.py'],cwd=d)
    assert census.splitlines()==(base/'demand.csv').read_bytes().splitlines()
    print('demand census identical')
    if '--build' in sys.argv:
        for n in ('positions.txt roots.txt qexpected.txt checks.csv plans.h plans.json oracle.tape edges.txt '
                  'bench.exe core_check.exe transfer/game.exe transfer/edges.txt transfer/positions.txt transfer/sequence.txt').split():
            (d/n).unlink()
        go('oracle.py')
        same('positions.txt roots.txt qexpected.txt')
        go('build.py')
        go('edges.py')
        same('checks.csv plans.h plans.json oracle.tape')
        go('clang++ -O3 -std=c++20 -march=native core_check.cpp -o core_check.exe')
        go('core_check.exe')
        go('faults.py')
        go('population.py','transfer')
        same('transfer/positions.txt transfer/sequence.txt')
        go('clang++ -O3 -std=c++20 -march=native game.cpp -o game.exe','transfer')
        result=sp.run([d/'transfer/game.exe','check'],cwd=d/'transfer',capture_output=True,check=True,timeout=300)
        def records(s):return [x for x in s.splitlines() if x.startswith(b'game ')]
        actual=records(result.stderr)
        assert len(actual)==8 and actual==records((base/'transfer/validate.txt.log').read_bytes())
        print('eight game records identical',flush=True)
        go('verify_edges.py','transfer')
    print('PASS')
