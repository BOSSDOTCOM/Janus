"""Build and validate the committed release in a separate Git export."""
import hashlib,sys,tempfile,subprocess as sp,zipfile,os
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*a):sp.run(a,check=True,timeout=240)
root=Path(__file__).resolve().parents[1]
os.chdir(root)
rev=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
print(rev,flush=True)
with tempfile.TemporaryDirectory(prefix='Janus01-') as t:
    tmp=Path(t)
    run('git','archive','-o',tmp/'files.zip','--format=zip',rev,'engine','release','lab','axiom','E12','E11/raw','E11/data')
    with zipfile.ZipFile(tmp/'files.zip') as z:z.extractall(tmp)
    os.chdir(tmp)
    try:
        for name in ['manifest','closing']:
            p=Path('E12',name+'.sha256')
            if p.exists():
                for l in p.read_text().splitlines():
                    h,f=l.split(' ',1);assert sha(Path(f))==h,f
                print('hash pass',name,flush=True)
        with zipfile.ZipFile('E12/dependencies/chess-1.11.2.zip') as z:z.extractall('out/ref12')
        run('cmake','-S','engine/v01','-B','out/p12','-G','Ninja','-DCMAKE_CXX_COMPILER=clang++')
        run('cmake','--build','out/p12')
        for f in Path('out/p12').glob('*.exe'):
            assert sha(f)==sha(Path('release/Janus-0.1',f.name)),f
            print('bitwise',f,sha(f),flush=True)
        for cmd in ['E12/check.py','E12/study.py','E12/wall.py','E12/audit/verify.py','E12/render.py','E12/audit/memory.py','axiom/interrupt.py']:
            run(sys.executable,'-B',cmd)
        print('PASS E12 private offline reconstruction')
    finally:os.chdir(root)
