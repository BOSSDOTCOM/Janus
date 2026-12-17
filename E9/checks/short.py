"""A warmed bound can give an exact value without the whole principal line."""
from pathlib import Path
import subprocess,tempfile,sys
assert __debug__
here=Path(__file__).resolve().parent
original=(here.parent/'search.h').read_text()
target='insufficient&&exact&&(retain(policy)||((policy==70||policy==71)&&d+q<=2))'
mutant='insufficient&&((exact&&retain(policy))||((policy==70||policy==71)&&d+q<=2))'
assert original.count(target)==1
with tempfile.TemporaryDirectory(dir=here) as tmp:
    for change in (False,True):
        p=Path(tmp)
        src=original.replace(target,mutant) if change else original
        (p/'search.h').write_text(src.replace('../engine/tactical.h','tactical.h'))
        exe=p/'short.exe'
        subprocess.run(['clang++','-O2','-std=c++20','-DCORE_PORTABLE','-I',str(p),'-I','..','-I','../../engine','short.cpp','-o',exe],cwd=here,check=True)
        proc=subprocess.run([exe],capture_output=True,cwd=here)
        print('mutant' if change else 'final',proc.stdout.decode().strip())
        assert proc.returncode==int(change) and proc.stdout.startswith(b'REJECT' if change else b'PASS')
