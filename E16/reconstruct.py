"""Single cold-checkout command. Historical receipts separate the tie extension."""
import subprocess as sp,sys,tempfile,zipfile
from pathlib import Path
def run(s,cwd=None):
 sp.run([sys.executable,'-B',*s.split()],check=True,cwd=cwd)
if __name__=='__main__':
 if 'extension' not in sys.argv:
    run('lab/setup_lab.py')
    run('E16/offline.py')
 rev=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
 print('context extension',rev,flush=True)
 with tempfile.TemporaryDirectory() as t:
    p=Path(t)
    sp.run(['git','archive','--format=zip','-o',p/'extra.zip',rev,'E12/dependencies','lab','E13/common.py','E13/features.py',
        'E14/lib.py','E14/bin/new.exe','E15/core15.py','E15/build15.py','E15/measure.py','E16/*.py','E16/strict-policy.json',
        'E16/training','E16/lessons/a','E16/lessons/b','E16/lessons/c','E16/results/ties.json'],check=True)
    with zipfile.ZipFile(p/'extra.zip') as z:z.extractall(p)
    run('lab/setup_lab.py',p);run('E16/ties.py',p)
 print('PASS context extension')
