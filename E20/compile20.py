"""Rebuild the hash-pinned training programs, including the scalar prediction probe."""
import tempfile
from util20 import *
def construct():
    pin(0)
    specifications={
        'train.exe':('train.cpp',),
        'ridge.exe':('add.cpp',),
        'prepare.exe':('prepare.cpp',),
        'predict.exe':('predict.cpp','-DAUTO_HEAD','-lbcrypt')
    }
    wanted=obj('contract.json')['trainers']
    assert specifications.keys()==wanted.keys()
    with tempfile.TemporaryDirectory(dir=O) as d:
        for name,(src,*flags) in specifications.items():
            target=Path(d)/name
            actual=build('E20/'+src,target,*flags)
            assert actual==wanted[name],(name,actual,wanted[name])
            old=O/name
            if not old.exists():target.rename(old)
            assert sha(old)==actual,(old,sha(old),actual)
            print('PASS',src,*flags,actual,flush=True)
if __name__=='__main__':construct()
