"""Rebuild committed E9 with fresh deterministic executions. No new timing trials."""
from pathlib import Path
import sys,tempfile,os,zipfile,hashlib,csv,subprocess as sp,concurrent.futures as cf
assert __debug__
root=Path(__file__).resolve().parents[1]
def run(*args):
    print('>',*args,flush=True)
    sp.run([sys.executable,'-B',*args],check=True)
def checksum(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def manifest(f):
    lines=Path(f).read_text().splitlines()
    for line in lines:
        h,p=line.split(' ',1)
        assert checksum(p)==h,p
    print(len(lines),f,'passed',flush=True)
def match(p,q):
    assert checksum(p)==checksum(q),(p,q)
def csvcheck(f,g):
    def lines(p):
        with p.open() as stream:
            for r in csv.DictReader(stream):
                r.pop('ns',None)
                yield r
    a=list(lines(f))
    assert a==list(lines(g)),g
    return len(a)
def confirm():
    run('confirm.py','fresh')
    run('port.py')
def rerun():
    run('sample.py','resurvey','pilot','old','train','dev')
    run('proof/replay.py')
    run('census.py','shadow2')
def reconstruct():
    manifest('archive.sha256')
    manifest('freeze.sha256')
    run('continuity.py')
    run('data/sample9.py')
    run('build.py')
    manifest('freeze.sha256')
    run('trials.py','dev')
    manifest('freeze.sha256')
    with cf.ThreadPoolExecutor(max_workers=2) as executor:
        jobs=[executor.submit(f) for f in (confirm,rerun)]
        for j in jobs:j.result()
    count=0
    for a,b in [('resurvey','survey'),('fresh','raw')]:
        for p in sorted(Path(a).glob('*.csv')):
            n=csvcheck(p,Path(b)/p.name)
            print(p,n,'matched',flush=True)
            count+=n
    assert count>30000
    print(count,'structural rows matched excluding diagnostic ns',flush=True)
    for f in Path('shadow').glob('*.csv'):match(f,Path('shadow2')/f.name)
    with cf.ThreadPoolExecutor(max_workers=3) as executor:
        def native():
            run('checks/run.py','offline','--quick')
            run('checks/short.py')
        def extra():
            run('checks/trees.py')
            run('proof/cross.py')
            run('../axiom/proofplan.py','model2')
            for f in Path('model').glob('*'):match(f,Path('model2')/f.name)
        more=[executor.submit(fn,*args) for fn,args in [(native,()),(extra,()),(run,('checks/deep.py','offlineProof'))]]
        for j in more:j.result()
    match('checks/external/proof.csv','checks/offlineProof/proof.csv')
    Path('analysis').rename('original')
    run('analysis.py')
    run('timing.py')
    run('figure.py')
    for f in Path('original').iterdir():match(f,Path('analysis')/f.name)
    print('PASS isolated E9 offline reconstruction')
def main():
    rev=sp.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    print('Exporting',rev,flush=True)
    with tempfile.TemporaryDirectory(prefix='proof9-') as folder:
        p=Path(folder)
        sp.run(['git','archive','--format=zip','-o',p/'j.zip',rev,'engine','axiom','E4','E5','E6','E7','E8','E9'],cwd=root,check=True)
        with zipfile.ZipFile(p/'j.zip') as z:z.extractall(p)
        os.chdir(p/'E9')
        try:reconstruct()
        finally:os.chdir(root)
if __name__=='__main__':main()
