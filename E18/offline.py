"""One-command isolated offline reconstruction. Run from the repository root."""
from pathlib import Path
import zipfile,tempfile,sys,subprocess as sp,time,datetime
def run():
 rev=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
 print('clean export',rev,datetime.datetime.now(datetime.timezone.utc),flush=True)
 begin=time.monotonic()
 with tempfile.TemporaryDirectory() as d:
    t=Path(d)
    sp.run(['git','archive','--format=zip','-o',t/'study.zip',rev,'E2','E4/chess','E5/games.txt','E5/transfer','E5/roots.txt','E6','E7/data','E8/data','E9/data','E10/data','E11/data','E12','E13','E14','E15','E16','E17','E18','lab','engine','release','axiom'],check=True)
    with zipfile.ZipFile(t/'study.zip') as z:z.extractall(t)
    def step(script):
        print('STEP',script,round(time.monotonic()-begin,2),flush=True)
        sp.run([sys.executable,'-B',*script.split()],check=True,cwd=t)
    step('lab/setup_lab.py')
    step('E17/core.py verify')
    step('E18/lab18.py verify')
    for s in ['lineage.py','audit.py','deploy.py prepare native portable','verify18.py','arena18.py plan','preflight.py','costs.py','diagnose.py','strength.py','independent.py','stress.py','limits.py','challenge.py','ceiling.py','collision.py','nullspace.py','explorer.py','lab18.py verify']:
        step('E18/'+s)
 print('PASS offline reconstruction',rev,round(time.monotonic()-begin,3),flush=True)
if __name__=='__main__':run()
