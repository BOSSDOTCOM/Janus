from lib import *
paths=[base/'axiom/masks14.py']+[p for p in sorted(root14.rglob('*')) if p.is_file() and p.name!='manifest.sha256' and '__pycache__' not in p.parts]
(root14/'manifest.sha256').write_bytes(''.join(sha(p)+' '+p.relative_to(base).as_posix()+'\n' for p in paths).encode())
