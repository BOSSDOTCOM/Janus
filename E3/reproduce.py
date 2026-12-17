"""Regenerate in a disposable directory. The historical record stays read-only."""
import sys,subprocess as sp,hashlib,tempfile,shutil,json
from pathlib import Path
assert __debug__, 'assertions required'
src=Path(__file__).resolve().parent
def verify(f):
    for line in (src/f).read_text().splitlines()[1:]:
        digest,p=line.split()
        assert hashlib.sha256((src/p).read_bytes()).hexdigest().upper()==digest.upper(),p
for f in ('freeze.txt','Transfer.freeze','manifest.txt'):verify(f)
print('Frozen identities and archived evidence PASS',flush=True)
with tempfile.TemporaryDirectory() as temp:
    tmp=Path(temp)
    for f in [*src.glob('*.py'),src/'Transfer.freeze',src/'Transfer.md']:shutil.copy2(f,tmp/f.name)
    def run(s):
        data=sp.check_output([sys.executable,*s.split()],cwd=tmp,timeout=120)
        print(s,'PASS',flush=True)
        return data.decode().splitlines()
    def matches(fn):
        assert (src/fn).read_bytes()==(tmp/fn).read_bytes(),fn
    for n,m,k,path,alloc in [(9,'case','F','primary.json','alloc.json'),(8,'transfer','T','transfer.json','transfer_alloc.json')]:
        run(f'run.py {n} {m} {path}')
        run(f'allocate.py {n} {m} {k} {alloc}')
        matches(path)
        matches(alloc)
    assert json.loads('\n'.join(run('check.py primary.json')))==json.loads((src/'primary.check').read_bytes())
    for cmd,fn in [('transfer_check.py transfer.json transfer_alloc.json','transfer.check'),
                   ('transfer_controls.py','transfer_controls.check')]:
        assert run(cmd)==(src/fn).read_text(encoding='utf-8-sig').splitlines(),fn
    run('price.py')
    matches('costs.csv')
    run('ledger.py')
    if '--scale' in sys.argv:
        run('scale.py')
        def stable(base):
            return [{k:v for k,v in json.loads(line).items() if k!='peak_bytes' and not k.endswith('_s')}
                    for line in (base/'scale.jsonl').read_text().splitlines()]
        assert stable(src)==stable(tmp)
    print('PASS archive match. No timing replication claimed.')
