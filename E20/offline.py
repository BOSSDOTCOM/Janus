"""Rebuild the recorded experiment in an expendable clean Git tree. Stdlib launcher."""
import os, sys, tempfile, subprocess as sp, time, datetime, tarfile, ctypes, shutil, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
# Include the frozen dependencies of inherited setup, verifiers and overlap exclusions.
sources='Learning.md E2 E4/chess E5/games.txt E5/transfer E5/roots.txt E6 E7/data E8/data E9/data E10/data E11/data E12 E13 E14 E15 E16 E17 E18 E19 E20 lab engine release axiom'.split()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds')
def pin():
    import ctypes.wintypes as w
    api=ctypes.windll.kernel32.SetProcessAffinityMask
    api.argtypes=(w.HANDLE,ctypes.c_size_t)
    if not api(w.HANDLE(-1),1):raise OSError('cannot reserve cpu 0')
def instructions(dev):
    yield from ['lab/setup_lab.py','E17/core.py verify','E18/lab18.py verify','E19/base19.py verify',
                'E20/sourcecheck.py independent']
    if not dev:yield 'E20/util20.py verify'
    for step in ('inherit.py offline','legacy20.py','sourcecheck.py census','compile20.py','traincheck.py',
             'parity.py','challenge.py','sanity.py','retrace20.py development','journey20.py pilot0','invoice20.py pilot','chargebook.py pilot','checks20.py pilot','qualify.py stage',
             'retrace20.py selection','scorecheck.py qualification','stats20.py power','closepilot.py','stress20.py','guard20.py','compare20.py fixture',
             'policies.py decide','sizing.py contract_setup','back.py','protect.py assignments',
             'entrants20.py package diagnostic preflight','detached20.py pilot0','contexts.py','tiny20.py solve exclude pairs','tinybench20.py practice','suffix20.py','livecost.py other',
             'pathcost.py compile','tape20.py compile practice','tapeaudit.py','tapereport.py trial','blocks20.py','panel20.py trial','retrace20.py practice','static20.py trial',
             'advice20.py trial','deadline20.py trial','staticreport.py trial','freereport.py trial','costreport.py trial',
             'routesreport.py trial','interaction20.py trial','grain20.py trial','coverage20.py trial'):
        yield 'E20/'+step
    if dev:yield 'E20/reconstruct.py trial'
    if not dev:
        for step in ('retrace20.py refit','alternate20.py rebuild','invoice20.py full','chargebook.py account','calls20.py','retrace20.py players','detached20.py f00','journey20.py f00',
                     'replay20.py protected','retrace20.py diagnose','static20.py matrix','tinybench20.py run','tinybench20.py report','tape20.py repeat','tapereport.py',
                     'compare20.py evaluate','scorecheck.py protected','advice20.py','deadline20.py','staticreport.py',
                     'freereport.py','costreport.py','routesreport.py','interaction20.py','grain20.py','coverage20.py'):
            yield 'E20/'+step
        yield 'E20/reconstruct.py'
        yield 'E20/util20.py verify'
    yield 'E20/sourcecheck.py independent'
def run():
    if not __debug__:raise RuntimeError('Python assertions must be enabled')
    if sys.argv[1:] not in ([],['--development']):raise SystemExit('usage: python -B E20/offline.py [--development]')
    dev='--development' in sys.argv
    os.chdir(root)
    pin()
    rev=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
    if Path(__file__).read_bytes()!=sp.check_output(['git','show',rev+':E20/offline.py']):
        raise SystemExit('commit this launcher before testing')
    print('E20 offline',rev,'development' if dev else 'complete',now(),flush=True)
    start=time.perf_counter()
    scratch=root/'out/e20';scratch.mkdir(parents=True,exist_ok=True)
    free=shutil.disk_usage(scratch).free
    if free < (16 if dev else 43)*1024**3:raise OSError('insufficient temporary space')
    env=dict(os.environ,PYTHONNOUSERSITE='1',PYTHONIOENCODING='utf-8',PIP_NO_INDEX='1')
    for k in ['PYTHONPATH','PYTHONOPTIMIZE','PYTHONSTARTUP']:env.pop(k,None)
    browser_api=root/'out/ui12/node_modules/playwright-core'
    if browser_api.is_dir():env['JANUS_BROWSER_API']=str(browser_api)
    def elapsed():return round(time.perf_counter()-start,3)
    with tempfile.TemporaryDirectory(dir=scratch,prefix='audit-') as d:
        base=Path(d)
        t=base/'repo';t.mkdir()
        arc=base/'source.tar'
        sp.run(['git','archive','--format=tar','-o',arc,rev,*sources],check=True)
        print('TAR',arc.stat().st_size,'elapsed',elapsed(),flush=True)
        with tarfile.open(arc,'r:') as g:
            g.extractall(t,filter='data')
        assert (t/'E20/Mandate.sha256').read_text().strip()==hashlib.sha256((t/'E20/Mandate.md').read_bytes()).hexdigest()
        assert not (t/'out').exists() and not (t/'.git').exists()
        # No externally supplied analysis, match manager, compiled scratch, live labels or source databases.
        for sub in instructions(dev):
            print('STEP',sub,'elapsed',elapsed(),flush=True)
            rc=sp.run([sys.executable,'-B',*sub.split()],cwd=t,env=env).returncode
            if rc:raise SystemExit(f'FAIL {sub} return {rc} at {now()}')
    print('PASS',('development' if dev else 'complete'),'clean reconstruction',rev,now(),'elapsed',elapsed(),'s',flush=True)
if __name__=='__main__':run()
