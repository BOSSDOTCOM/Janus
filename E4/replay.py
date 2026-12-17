"""Read-only archive replay. --build adds fresh Windows compiler checks. --new PATH runs a new main campaign."""
import sys,tempfile,shutil,subprocess as sp,hashlib,json,csv
from pathlib import Path
assert __debug__
src=Path(__file__).resolve().parent
def cp(dst,p):
    (dst/p).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(src/p,dst/p)
def run(dir,*args):
    result=sp.run([sys.executable,*args],cwd=dir,capture_output=True,timeout=180)
    if result.returncode:
        print(result.stdout.decode(errors='replace'),result.stderr.decode(errors='replace'))
        result.check_returncode()
    print('PASS',*args,flush=True)
    return result.stdout
def source(dst):
    for p in ['../E3/primary.json', 'methods.h','trial.cpp','cal.cpp','Protocol.md','Lock.md','ChessProtocol.md','chess/protocol.freeze','chess/chess-1.11.2.tar.gz','chess/generate.py','chess/slider.cpp','chess/reproduce.py','chess/analysis.py']:
        cp(dst,p)
    for p in src.glob('*.py'):cp(dst,p.name)
def identical(dst,p):
    assert (src/p).read_bytes()==(dst/p).read_bytes(),p
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check_hashes():
    for line in (src/'archive.sha256').read_text().splitlines():
        h,p=line.split(' ',1)
        assert digest(src/p)==h,p
    lines=(src/'chess/candidate.freeze').read_text().splitlines()[1:]
    for line in lines:
        h,p=line.split()
        assert digest(src/'chess'/p)==h,p
    print('PASS archive digests and chess manifest',flush=True)
check_hashes()
if '--new' in sys.argv:
    d=Path(sys.argv[sys.argv.index('--new')+1]).resolve()
    d.mkdir(parents=True,exist_ok=False)
    w=d/'E4';w.mkdir()
    source(w)
    run(w,'build.py')
    run(w,'collect.py')
    run(w,'score.py')
    run(w,'diagnostics.py')
    print('New data only in',w)
    sys.exit()
run(src,'check_groups.py')
out=run(src,'audit_results.py').decode()
print('\n'.join(x for x in out.splitlines() if x.startswith(('within case','whole sweep','diagnostic width','36 forecast'))))
run(src/'chess','analysis.py','candidate.csv')
run(src/'chess','accounting.py')
with tempfile.TemporaryDirectory() as t:
    w=Path(t)/'E4';w.mkdir();source(w)
    for p in ['test.csv','dev.csv','cal.csv','short.csv','long.csv','trial.full.gz','cal.full.gz']:cp(w,p)
    run(w,'derive.py')
    identical(w,'derived.h');identical(w,'discovery.json')
    run(w,'predict.py')
    identical(w,'policy.txt')
    def forecasts(d):
        obj=json.loads((d/'forecast.json').read_text())
        for v in obj.values():v.pop('policy_build_ns')
        return obj
    assert forecasts(w)==forecasts(src)
    run(w,'score.py')
    run(w,'diagnostics.py')
    run(w,'inspect_code.py')
    for p in ('medians.csv','probes.csv','workloads.csv','code.csv'):identical(w,p)
    def rows(d):
        return [list(v.values())[:6] for v in csv.DictReader(open(d/'policies.csv'))]
    assert rows(w)==rows(src)
    if '--build' in sys.argv:
        run(w,'build.py')
        identical(w,'traces.csv')
        run(w/'chess','reproduce.py','rebuild')
        run(w/'chess','reproduce.py','verify','recheck')
        for p in ['all.txt','captures.txt','quiet.txt','stress.txt','walks.tsv','fixtures.txt']:
            identical(w,'chess/'+p)
    print('PASS verified results, no decision-bearing timings repeated.')
