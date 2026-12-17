"""Run against committed HEAD, offline on recorded build machine."""
from common import *
import tempfile,zipfile
rev=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
print('export',rev,flush=True)
def run(args):
 sp.run([sys.executable,'-B',*args.split()],check=True,timeout=240)
with tempfile.TemporaryDirectory() as t:
 tmp=Path(t)
 sp.run(['git','archive','-o',tmp/'files.zip','--format=zip',rev,'E13','E12','engine','lab','release','axiom'],check=True)
 with zipfile.ZipFile(tmp/'files.zip') as z:z.extractall(tmp)
 os.chdir(tmp)
 try:
    for p in ['E12/manifest.sha256','E13/manifest.sha256']:
        if Path(p).exists():
            for line in Path(p).read_text().splitlines():
                h,file=line.split(' ',1)
                assert sha(Path(file))==h,file
            print('integrity',p,flush=True)
    run('lab/setup_lab.py')
    run('E13/castle.py --extract')
    run('E13/counts.py')
    run('E13/fit.py')
    assert sha(Path('E13/weights.inc'))==sha(home/'weights.inc')
    run('E13/build.py --portable')
    for k in ['x.exe','portable.exe']:
        assert sha(Path('out/e13')/k)==sha(Path('E13/bin')/k)
    print('bitwise builds pass',flush=True)
    for q in ['verify','portable','hla','quality dev','challenge','explain','analyze decision contest','audit','behavior','sensitivity','render --verify']:
        a,*b=q.split()
        run('E13/'+a+'.py '+' '.join(b))
    print('PASS E13 independent offline rebuild')
 finally:os.chdir(base)
