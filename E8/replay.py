"""Offline reconstruction in a clean temporary Git export. Never replaces physical measurements."""
from pathlib import Path
import os,sys,csv,hashlib,tempfile,zipfile,subprocess as sp,concurrent.futures as cf
assert __debug__
root=Path(__file__).resolve().parents[1]
def run(*args,where=None,quiet=False):
    print('>',*args,flush=True)
    sp.run([sys.executable,'-B',*args],cwd=where,check=True,stdout=sp.DEVNULL if quiet else None)
def same(a,b):
    assert Path(a).read_bytes()==Path(b).read_bytes(),(a,b)
def stripped(f):
    with f.open() as stream:
        for r in csv.DictReader(stream):
            r.pop('ns',None)
            yield r
def manifest(name):
    for line in Path(name).read_text().splitlines():
        h,path=line.split(' ',1)
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h,path
def compile_run(name,output):
    exe=Path('../out')/(name+'.exe')
    sp.run(['clang++','-std=c++20','-O3','-march=native',name+'.cpp','-o',exe],check=True)
    with open(output,'xb') as f:sp.run([exe],check=True,stdout=f,timeout=220)
def redo():
    from sample import sample,usual
    from develop import pool
    from confirm import jobs
    def training():
        sample('train','grammar',4,256,[0,1,2,3]+list(range(20,44)))
        sample('train','train4',4,1024,usual)
        sample('train','train5',5,192,usual[:10])
        for tag,d,n in [('learn4',4,256),('learn5',5,64)]:
            sample('train',tag,d,n,[0,1,2,3,5]+list(range(13,20))+list(range(50,74)))
        sample('dev','dev',4,256,pool)
    def probes():
        compile_run('anchors','raw/anchors.csv')
        compile_run('watch','newwatch.csv')
        same('newwatch.csv','watch.csv')
        run('sensitivity.py','newshifts')
        for p in Path('shifts').glob('*.csv'):
            assert list(stripped(p))==list(stripped(Path('newshifts')/p.name)),p
        jobs('balanced')
    with cf.ThreadPoolExecutor(max_workers=3) as executor:
        tasks=[executor.submit(f) for f in (training,probes,lambda:jobs('test'),lambda:jobs('replica'))]
        for t in tasks:t.result()
    count=0
    for f in sorted(Path('raw').glob('*.csv')):
        r=list(stripped(f))
        assert r==list(stripped(Path('old')/f.name)),f
        print(f,len(r),'matched')
        count+=len(r)
    assert count>80000
    print('Replayed',count,'main rows plus sensitivities and monitoring')
def main():
    sha=sp.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    print('Exporting',sha,flush=True)
    with tempfile.TemporaryDirectory(prefix='E8-') as work:
        p=Path(work)
        sp.run(['git','archive','--format=zip','-o',p/'j.zip',sha,'E4','E5','E6','E7','E8','engine','axiom'],cwd=root,check=True)
        with zipfile.ZipFile(p/'j.zip') as z:z.extractall(p)
        os.chdir(p/'E8')
        try:
            # Import replay helpers only from the isolated export.
            sys.path.insert(0,str(p/'E8'))
            manifest('freeze.sha256')
            if Path('archive.sha256').exists():manifest('archive.sha256')
            # Audit original timing/build identities before compiling in this scratch tree.
            run('audit/recalc.py','--point')
            run('clockreview/check.py')
            run('continuity.py')
            run('integrity.py',where='data')
            run('corpus.py',where='data')
            run('verify.py',where='channels')
            run('build.py')
            for line in Path('freeze.sha256').read_text().splitlines():
                h,f=line.split(' ',1)
                if f.endswith(('.cpp','.h')):assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
            # Model choice deliberately uses original measured ns.
            run('learn.py',quiet=True)
            run('develop.py','contest')
            run('forensic/replay.py')
            run('forensic/check.py')
            for f in ['nominees.json','raw/contest.csv','raw/objectives.csv','forensic/events.csv','forensic/candidates.csv']:
                h=next(x.split()[0] for x in Path('freeze.sha256').read_text().splitlines() if x.endswith(' '+f))
                assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
            run('checks/review.py','--output','isolated','--modes','native','portable','--no-faults')
            run('external/verify.py','isolated')
            Path('analysis').rename('derived')
            run('analysis.py')
            run('timing.py')
            run('signals.py')
            run('figure.py')
            for f in Path('analysis').iterdir():same(f,Path('derived')/f.name)
            run('port.py')
            run('compact.py')
            run('identity.py','isolated_identity')
            for f in Path('identity').glob('*.csv'):same(f,Path('isolated_identity')/f.name)
            Path('raw').rename('old');Path('raw').mkdir()
            redo()
            print('PASS clean E8 offline reconstruction')
        finally:os.chdir(root)
if __name__=='__main__':main()
