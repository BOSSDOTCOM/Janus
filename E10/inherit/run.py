"""Collect or replay six deterministic segments. No network. Python 3.12."""
from pathlib import Path
import subprocess as sp,hashlib,time,sys,csv,tempfile,os
from patch import make
os.chdir(Path(__file__).resolve().parent)
assert __debug__ and Path('Protocol.md').read_bytes()
assert hashlib.sha256(Path('Protocol.md').read_bytes()).hexdigest()=='2300f5a236c8262b6d46f2ba81db345bbb2eb438b091143b9fd26c8f3810e136'
def game_rows(a):
    return [(s[1],s[-1]) for s in (r.split('|') for r in Path(f'../../E9/data/{a}.txt').read_text().splitlines())]
def verify(a,d,g,data):
    truth={r['game']:r for r in csv.DictReader(open(f'../../E9/raw/{a}{d}.csv')) if r['method']=='8'}
    baseline=[]
    for r in csv.DictReader(data.decode().splitlines()):
        assert r['score']==truth[r['game']]['value']
        if r['rule']==r['mask']=='0':
            baseline.append(r['game'])
            for k in ['pv','n']:assert r[k]==truth[r['game']][k]
    assert baseline==[i for i,_ in g]
def run(out,limit=None):
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        temp=Path(t)
        make(temp/'hook.h')
        exe=temp/'i.exe'
        sp.run(['clang++','-std=c++20','-O3','-march=native','-I../../engine','-I'+str(temp),'intervene.cpp','-o',exe],check=True)
        for d,n in [(4,128),(5,128),(6,24)]:
            for a in ['test','replica']:
                f=out/f'{a}{d}.csv'
                sample=game_rows(a)[:n if limit is None else limit]
                given=''.join(f'{i} {s}\n' for i,s in sample).encode()
                before=time.monotonic()
                if not f.exists():
                    part=f.with_suffix('.part')
                    with part.open('xb') as dst:
                        sp.run([exe,str(d)],check=True,timeout=240,input=given,stdout=dst)
                    verify(a,d,sample,part.read_bytes())
                    part.rename(f)
                b=f.read_bytes()
                verify(a,d,sample,b)
                print(f.name,len(b),hashlib.sha256(b).hexdigest(),round(time.monotonic()-before,2),flush=True)
                if limit is not None: return
if __name__=='__main__':
    if len(sys.argv)>1:
        run(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as t:
            run(Path(t))
            for f in Path(t).glob('*.csv'):
                assert f.read_bytes()==(Path('traces')/f.name).read_bytes(),f.name
        print('PASS six inheritance segments')
