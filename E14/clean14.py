"""Replay from committed source and raw records without network or original output tree."""
from lib import *
import tempfile,zipfile
rev=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
print('export',rev,flush=True)
def run(args):
 print(args,flush=True)
 sp.run([sys.executable,'-B',*args.split()],check=True,timeout=360)
with tempfile.TemporaryDirectory() as t:
 tmp=Path(t)
 sp.run(['git','archive','-o',tmp/'files.zip','--format=zip',rev,'E14','E13','E12','engine','lab','release','axiom'],check=True)
 with zipfile.ZipFile(tmp/'files.zip') as z:z.extractall(tmp)
 os.chdir(tmp)
 try:
    for name in ['E12','E13','E14']:
        for line in Path(name+'/manifest.sha256').read_text().splitlines():
            h,file=line.split(' ',1)
            assert sha(Path(file))==h,file
        print('integrity',name,flush=True)
    run('lab/setup_lab.py')
    run('E13/build.py')
    assert sha(Path('out/e13/x.exe'))==sha(Path('E13/bin/x.exe'))
    run('axiom/masks14.py')
    for k in ['plan.json','masks.inc']:assert sha(Path('E14')/k)==sha(root14/k)
    run('E14/make.py')
    for k,h in get('pins.json').items():
        if Path(k).exists():assert sha(Path(k))==h,k
        else:assert k.startswith(('out\\sf','out\\fc')),k
    run('E14/verify14.py')
    run('E14/attacks14.py')
    run('E14/contest.py again')
    run('E14/analysis14.py')
    run('E14/front.py')
    run('E14/risk.py')
    run('E14/audit14.py')
    run('E14/render14.py verify')
    print('PASS clean offline E14')
 finally:os.chdir(base)
