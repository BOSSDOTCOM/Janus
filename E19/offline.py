"""One-command isolated offline reconstruction. Run from the repository root."""
from pathlib import Path
import zipfile,tempfile,sys,subprocess as sp,time,datetime
def run():
 rev=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
 print('clean export',rev,datetime.datetime.now(datetime.timezone.utc),flush=True)
 begin=time.monotonic()
 with tempfile.TemporaryDirectory() as d:
    t=Path(d)
    sp.run(['git','archive','--format=zip','-o',t/'study.zip',rev,'E2','E4/chess','E5/games.txt','E5/transfer','E5/roots.txt','E6','E7/data','E8/data','E9/data','E10/data','E11/data','E12','E13','E14','E15','E16','E17','E18','E19','lab','engine','release','axiom'],check=True)
    with zipfile.ZipFile(t/'study.zip') as z:z.extractall(t)
    def step(script):
        print('STEP',script,round(time.monotonic()-begin,2),flush=True)
        sp.run([sys.executable,'-B',*script.split()],check=True,cwd=t)
    step('lab/setup_lab.py')
    step('E17/core.py verify')
    step('E18/lab18.py verify')
    step('E19/base19.py verify')
    step('E19/defenses19.py')
    for s in ['lineage19.py','algebra19.py','rules19.py replay','receipts19.py fixed validation core','learning19.py fixed validation core','fixtures19.py','infer19.py power','deploy19.py vprepare vbuild prepare native portable','verify19.py','quality19.py select','play19.py plan','checkplan19.py offline','panel19.py select','infer19.py gate','strength19.py','independent19.py','stress19.py','remove19.py','effects19.py','challenge19.py','review19.py','rates19.py','explorer19.py','base19.py verify']:
        step('E19/'+s)
 print('PASS offline reconstruction',rev,round(time.monotonic()-begin,3),flush=True)
if __name__=='__main__':run()
