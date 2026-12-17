"""Verify all deterministic proof ledgers with a fresh scratch run."""
import tempfile,pathlib as p,subprocess as sp,sys
assert __debug__
here=p.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(dir=here) as td:
    td=p.Path(td)
    for s in ['run','account','mix','oracle']:
        sp.run([sys.executable,'-B',s+'.py',td.name],cwd=here,check=True,stdout=sp.DEVNULL)
    files=list((here/'original').glob('*.csv'))
    assert len(files)==6
    for f in sorted(files):
        assert f.read_bytes()==(td/f.name).read_bytes()
        print(f.name,'matched')
print('PASS proof replay')
