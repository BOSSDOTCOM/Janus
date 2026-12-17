"""Offline export of committed components only. No external games or analyst runs."""
from core15 import *
import tempfile,zipfile
def run(args):
 print(args,flush=True)
 sp.run([sys.executable,'-B',*args.split()],check=True,timeout=600)
rev=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
print('clean export',rev,flush=True)
with tempfile.TemporaryDirectory() as t:
 tmp=Path(t)
 sp.run(['git','archive','-o',tmp/'files.zip','--format=zip',rev,'E12','E13','E14','E15','release','lab','engine','axiom'],check=True)
 with zipfile.ZipFile(tmp/'files.zip') as z:z.extractall(tmp)
 os.chdir(tmp)
 try:
    for name in ['E12','E13','E14','E15']:
        for line in Path(name+'/manifest.sha256').read_text().splitlines():
            h,file=line.split(' ',1)
            assert sha(Path(file))==h,file
        print('verified',name,flush=True)
    for f in Path('E15').glob('lock-*.json'):
        for filename,h in json.load(open(f))['files'].items():
            assert sha(Path(filename))==h,filename
    run('lab/setup_lab.py')
    run('E15/prior.py')
    run('E15/prefix.py')
    for args in ['reduced.py','train15.py select fit','build15.py','verify15.py','credit.py synth l1 l2','contrasts.py pilot m1 m2','lineage.py','mutations.py','score.py frozen learned','audit.py','render.py verify']:
        run('E15/'+args)
    print('PASS deterministic offline reconstruction')
 finally:os.chdir(base)
