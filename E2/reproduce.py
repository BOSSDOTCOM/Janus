"""Run all deterministic checks in a temporary copy. Preserve the original records."""
import hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path

assert __debug__,"Do not disable assertions"
src=Path(__file__).resolve().parent
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()
def run(*args):
    p=subprocess.run([sys.executable,*args],cwd=tmp,capture_output=True,text=True,timeout=120)
    if p.returncode:
        print(p.stdout,p.stderr)
        p.check_returncode()
    return p.stdout

for file,start in [('freeze.txt',1),('T.freeze',0),('transfer-freeze.txt',0)]:
    for line in (src/file).read_text().splitlines()[start:]:
        h,name=line.split()
        assert digest(src/name)==h,name
print('freeze hashes PASS')
with tempfile.TemporaryDirectory() as folder:
    tmp=Path(folder)
    for path in src.glob('*.py'):
        shutil.copyfile(path,tmp/path.name)
    shutil.copyfile(src/'freeze.txt',tmp/'freeze.txt')
    shutil.copyfile(src/'Protocol.md',tmp/'Protocol.md')
    run('rays.py')
    run('transfer_gen.py')
    run('transfer_check.py','--pre')
    for task in 'ABT':
        run('run.py',task+'.input')
        run('audit.py',task)
        for suffix in ('.input','.json','.plans','.audit'):
            name=task+suffix
            assert json.loads((tmp/name).read_bytes())==json.loads((src/name).read_bytes()),name
        if task in 'AB':
            check=run('verify.py',task,task+'.json')
            assert json.loads(check)==json.loads((src/(task+'.check')).read_bytes())
        print(task,'regeneration and verification PASS')
    print(run('controls.py'))
    print(run('transfer_verify.py'))
    if '--scale' in sys.argv:
        print(run('scale.py'))
        def semantic(f):
            for line in f.read_text().splitlines():
                yield {k:v for k,v in json.loads(line).items()
                       if not k.endswith('_s') and k!='peak_bytes'}
        assert list(semantic(tmp/'scale.jsonl'))==list(semantic(src/'scale.jsonl'))
        print('scaling counts PASS')
print('PASS')
