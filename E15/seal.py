from core15 import *
files=[p for p in sorted(here.rglob('*')) if p.is_file() and p.name!='manifest.sha256' and '__pycache__' not in p.parts]
(here/'manifest.sha256').write_bytes(''.join(sha(p)+' '+p.relative_to(base).as_posix()+'\n' for p in files).encode())
print('sealed',len(files),sum(p.stat().st_size for p in files),'bytes')
