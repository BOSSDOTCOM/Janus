"""Offline, isolated reproduction from the committed tree. Never time a new campaign."""
import sys,subprocess as sp,tempfile,zipfile,hashlib,csv,os
from pathlib import Path
assert __debug__
root=Path(__file__).resolve().parents[1]
def run(*args,cwd=None):
    print('>',*args,flush=True)
    sp.run([sys.executable,'-B',*args],cwd=cwd,check=True)
def equal(a,b):
    assert Path(a).read_bytes()==Path(b).read_bytes(),(a,b)
def verify(file):
    for s in Path(file).read_text().splitlines():
        h,p=s.split(' ',1)
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
def strip(path):
    with path.open() as f:
        for r in csv.DictReader(f):
            r.pop('ns')
            yield r
with tempfile.TemporaryDirectory(prefix='Janus') as scratch:
    dst=Path(scratch)
    commit=sp.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    print('Checking',commit,flush=True)
    sp.run(['git','archive','--format=zip','-o',dst/'source.zip',commit,'engine','axiom','E4','E5','E6','E7'],cwd=root,check=True)
    with zipfile.ZipFile(dst/'source.zip') as z:z.extractall(dst)
    os.chdir(dst/'E7')
    try:
        verify('freeze.sha256')
        if Path('archive.sha256').exists():verify('archive.sha256')
        run('select_games.py',cwd='data')
        run('reference.py',cwd='data')
        run('review.py')
        run('driver.py')
        run('analysis.py',cwd='cal')
        run('analyze.py','recomputed')
        run('figure.py','recomputed')
        for p in Path('analysis').iterdir():
            if p.name!='attribution.csv':equal(p,Path('recomputed')/p.name)
        for name,options in [('deep',[]),('tail',['--tail'])]:
            lines=sp.check_output([sys.executable,'-B','deepcheck.py',*options],text=True)
            assert lines==Path('checks',name+'.csv').read_text()
            print('Independent D4',name,len(lines.splitlines())-1,flush=True)
        for folder in ['.','train5','test4','replica4']:
            run('summarize.py' if folder=='.' else '../summarize.py',cwd=Path('proof')/folder)
        run('check.py','--output','recheck')
        run('build.py')
        sp.run(['clang++','-O3','-std=c++20','-march=native','-Wall','-Wextra','channels.cpp','-o','channels.exe'],check=True)
        with open('fresh.csv','xb') as f:
            sp.run([Path('channels.exe').resolve()],stdout=f,check=True,timeout=120)
        equal('fresh.csv','evidence/channels.csv')
        run('channels.py','fresh.csv','recomputed/attribution.csv')
        equal('analysis/attribution.csv','recomputed/attribution.csv')
        for case in ('tail','isolate'):
            run(case+'.py','new_'+case+'.csv')
            equal('new_'+case+'.csv','evidence/'+case+'.csv')
        src=Path('evidence')
        src.rename('old')
        src.mkdir()
        run('explore.py')
        run('../axiom/acquisition.py','evidence','relearn')
        run('../axiom/simplify.py','relearn')
        for p in Path('relearn').iterdir():equal(p,Path('fit')/p.name)
        run('confirm.py')
        for d,n in [(3,10000),(4,32)]:
            with (src/f'inside_train{d}.csv').open('xb') as f:
                sp.run([Path('inside.exe').resolve(),'train',str(d),str(n)],stdout=f,check=True)
        with (src/'validation.csv').open('xb') as f:
            sp.run([Path('collect.exe').resolve(),'dev','4','0','0','skip,buy,axiom,simple,historical,random','fit/policy.txt'],stdout=f,check=True)
        total=0
        for p in sorted(src.iterdir()):
            old=Path('old')/p.name
            if p.suffix=='.csv' and not p.name.startswith('inside'):
                rows=list(strip(p))
                assert rows==list(strip(old)),p
                total+=len(rows)
            else:equal(old,p)
            print(p.name,'OK')
        print('PASS independent reconstruction, refit, native replay',total,'search rows plus child forks, traces and edges')
    finally:
        os.chdir(root)
