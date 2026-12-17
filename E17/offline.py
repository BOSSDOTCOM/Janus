"""Rebuild and recalculate inside a new git archive. No manager or teacher distribution required."""
import sys,subprocess as sp,os,tempfile,zipfile
from pathlib import Path
def run(s):
 print(s,flush=True)
 sp.run([sys.executable,'-B',*s.split()],check=True)
if __name__=='__main__':
 rev=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
 print('clean export',rev,flush=True)
 orig=Path.cwd()
 with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    sp.run(['git','archive','--format=zip','-o',t/'study.zip',rev,'E2','E12','E13','E14','E15','E16','E17','lab','engine','release','axiom'],check=True)
    with zipfile.ZipFile(t/'study.zip') as z:z.extractall(t)
    try:
        os.chdir(t)
        run('lab/setup_lab.py')
        run('E16/lock16.py verify')
        for step in ['core.py verify','lineage.py','recover17.py','learn.py','marginal.py','models.py prepare native portable',
           'check17.py','verify17.py','stream17.py checks','prices.py','examine17.py rebuild','survey.py frame','survey.py report',
           'inference.py','report17.py test repeat games','independent.py val test repeat games','render17.py','core.py verify']:
            run('E17/'+step)
        print('PASS clean E17 reconstruction',rev,flush=True)
    finally:os.chdir(orig)
