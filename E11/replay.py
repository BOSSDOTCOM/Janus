"""Verify a private git archive with the compiler and local reference code only."""
import os,sys,subprocess as sp,hashlib,tempfile,zipfile,csv,concurrent.futures as cf
from pathlib import Path
assert __debug__
def call(*args):
 print('>',*args,flush=True)
 sp.run([sys.executable,'-B',*args],check=True,timeout=420)
def equal(args,receipt):
 result=sp.check_output([sys.executable,'-B',*args],timeout=420)
 raw=Path(receipt).read_bytes()
 assert result.decode().splitlines()==raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig').splitlines(),receipt
 print('matched',receipt,flush=True)
def manifest(name):
 rows=Path(name+'.sha256').read_text().splitlines()
 for line in rows:
  h,f=line.split(' ',1)
  assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
 print(name,len(rows),'verified',flush=True)
def prep():
 for k in ['freeze','archive','supplement']:
  if k!='supplement' or Path(k+'.sha256').exists():manifest(k)
 equal(['parent.py'],'parent.log')
 call('data/sample.py')
 equal(['data/overlap.py'],'data/overlap.log')
 equal(['../axiom/suffix.py','derived.h'],'axiom.log')
 call('build.py')
 call('run.py','repeat')
 total=0
 for f in sorted(Path('repeat').glob('*.csv')):
  def structural(p):
   for row in csv.DictReader(open(p)):
    del row['ns']
    yield row
  rows=list(structural(f))
  assert rows==list(structural(Path('raw',f.name))),f
  total+=len(rows)
 print('structural rows matched',total,flush=True)
def checks():
 equal(['verify.py','--brief'],'audit/repeat.log')
 equal(['audit/extra.py'],'audit/extra.log')
 equal(['audit/direct.py','repeat'],'audit/direct.csv')
def census():
 call('census.py','again.csv')
 assert Path('again.csv').read_bytes()==Path('census.csv').read_bytes()
 equal(['counts.py'],'counts.log')
 call('port.py','repeat')
def analysis():
 equal(['post.py'],'phases.log')
 Path('analysis').rename('recorded')
 for f in ['analysis.py','detail.py','figure.py']:call(f)
 for f in Path('recorded').iterdir():assert f.read_bytes()==Path('analysis',f.name).read_bytes(),f
 equal(['audit/matched.py'],'audit/matched.log')
 sp.run(['node','figure-check.js'],check=True)
def main():
 prep()
 with cf.ThreadPoolExecutor(3) as pool:
  jobs=[pool.submit(checks),pool.submit(census),pool.submit(equal,['audit/decisions.py','repeat'],'audit/decisions.csv')]
  for j in jobs:j.result()
 analysis()
 print('PASS independent offline E11 reconstruction')
if __name__=='__main__':
 root=Path(__file__).resolve().parents[1]
 rev=sp.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
 print('commit',rev,flush=True)
 with tempfile.TemporaryDirectory(prefix='janus11-') as t:
  f=Path(t)/'source.zip'
  sp.run(['git','archive','--format=zip','-o',f,rev,'engine','axiom',*['E'+str(i) for i in range(4,12)]],cwd=root,check=True)
  with zipfile.ZipFile(f) as z:z.extractall(t)
  os.chdir(Path(t)/'E11')
  try:main()
  finally:os.chdir(root)
