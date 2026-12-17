"""Private committed-tree replay. Parent data and clocks are immutable."""
from pathlib import Path
import tempfile,zipfile,subprocess as sp,sys,os,hashlib,csv,concurrent.futures as cf
assert __debug__
def identity(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def manifest(name):
 lines=Path(name+'.sha256').read_text().splitlines()
 for line in lines:
  h,f=line.split(' ',1)
  assert identity(f)==h,f
 print(len(lines),name,'verified',flush=True)
def run(*args):
 print('>',*args,flush=True)
 return sp.run([sys.executable,'-B',*args],check=True,timeout=720,capture_output=False)
def compare(x,y):
 for p in sorted(Path(x).iterdir()):
  assert identity(p)==identity(Path(y)/p.name),p
 print(x,'exact',flush=True)
def proofs():
 got=sp.check_output([sys.executable,'-B','checks/deep.py','repeat'],timeout=240)
 assert got.splitlines()==Path('checks/independent.csv').read_bytes().splitlines()
 print('external decisions',len(got.splitlines())-1,flush=True)
 run('checks/quick.py','--brief')
 run('checks/observe.py')
def work():
 manifest('archive')
 manifest('freeze')
 run('parent.py')
 run('data/sample10.py')
 run('build.py')
 run('trial.py')
 manifest('freeze')
 run('confirm.py','repeat')
 n=0
 for f in sorted(Path('repeat').glob('*.csv')):
  def structural(path):
   with path.open() as inp:
    for r in csv.DictReader(inp):
     del r['ns']
     yield r
  rows=list(structural(f))
  assert rows==list(structural(Path('raw')/f.name)),f
  n+=len(rows)
 assert n==9864
 print('all',n,'structural rows matched excluding ns',flush=True)
 with cf.ThreadPoolExecutor(3) as pool:
  jobs=[pool.submit(proofs),pool.submit(run,'port.py'),pool.submit(run,'lifetime.py','life2')]
  for job in jobs:job.result()
 compare('life','life2')
 run('../axiom/retention.py','model2')
 compare('model','model2')
 run('inherit/verify.py')
 run('checks/logic.py')
 Path('analysis').rename('original')
 run('analysis.py')
 run('figure.py')
 compare('original','analysis')
 t=sp.check_output([sys.executable,'-B','audit/clocks.py','--complete','--point'],timeout=180)
 print(t.decode().splitlines()[-1])
 print('PASS clean E10 offline reconstruction')
if __name__=='__main__':
 root=Path(__file__).resolve().parents[1]
 rev=sp.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
 print('commit',rev,flush=True)
 with tempfile.TemporaryDirectory(prefix='janus10-') as tmp:
  p=Path(tmp)
  sp.run(['git','archive','--format=zip','-o',p/'files.zip',rev,'engine','axiom','E4','E5','E6','E7','E8','E9','E10'],cwd=root,check=True)
  with zipfile.ZipFile(p/'files.zip') as z:z.extractall(p)
  os.chdir(p/'E10')
  try:work()
  finally:os.chdir(root)
