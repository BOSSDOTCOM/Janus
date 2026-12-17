"""Clean local reproduction. Exact execution paths for this host, no downloads."""
from common16 import *
import tempfile,zipfile
def check(command):
 print(command,flush=True)
 sp.run([sys.executable,'-B',*command.split()],timeout=1200,check=True)
if __name__=='__main__':
 rev=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
 print('E16 offline source',rev,stamp(),flush=True)
 with tempfile.TemporaryDirectory() as temp:
    tmp=Path(temp)
    sp.run(['git','archive','--format=zip','-o',tmp/'copy.zip',rev,'E2','E12','E13','E14','E15','E16','lab','engine','release','axiom'],check=True)
    with zipfile.ZipFile(tmp/'copy.zip') as z:z.extractall(tmp)
    os.chdir(tmp)
    try:
        check('lab/setup_lab.py')
        for k in ('E12','E13','E14','E15'):
            for line in Path(k+'/manifest.sha256').read_text().splitlines():
                h,f=line.split(' ',1)
                assert sha(Path(f))==h,f
        print('inherited manifests pass',flush=True)
        for args in ['lock16.py verify','recover.py','split.py','tiny.py','certificate.py challenge finite samples','collect.py =policy =a =b =c',
              'make16.py policy abc final portable','develop.py','develop.py strict','student.py cross','auditfit.py',
              'verify16.py','replies.py','echo16.py','audit16.py train fault','replan.py','analyze.py test repeat games',
              'audit16.py games val test repeat','bill.py','stress.py','second.py','render16.py','lock16.py verify']:
            check('E16/'+args)
        print('PASS clean E16 replay',stamp(),flush=True)
    finally:os.chdir(base)
