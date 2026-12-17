"""Validate local imports and byte commitments. No network, queries or labels."""
from pathlib import Path
import hashlib,sys
sys.dont_write_bytecode=True
data=Path(__file__).resolve().parent
root=data.parents[1]
paths=[root/'E4/chess/chess-1.11.2/chess/__init__.py']
paths.extend(root/'E5'/part for part in ['oracle.py','games.py','games.txt','roots.txt','transfer/heldout.txt','transfer/sequence.txt'])
paths.append(root/'E6/corpus/population.py')
for group in ['corpus','replica/corpus']:
    paths.extend(root/'E6'/group/item for item in ['roots.txt','sample.txt'])
paths.extend(root/'E7/data'/part for part in ['select_games.py','source.json','reference.txt','train.txt','dev.txt','test.txt','natural.txt','replica.txt'])
paths.extend(data/name for name in ['Selection.md','corpus.py','diagnosis.py','diagnosis.txt'])
for arm in ['train','dev','test','replica','balanced']:
    paths.extend(data/(arm+ext) for ext in ['.txt','.json'])
paths.extend([root/'engine/board.h',data/'verify.cpp',data/'native.txt',data/'Amendment.md',data/'amend.py',data/'integrity.py'])
paths.extend(sorted((data/'initial').glob('*.*')))
content=''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(root).as_posix()+'\n' for p in paths).encode('ascii')
out=data/'SHA256SUMS'
if '--record' in sys.argv and not out.exists():out.write_bytes(content)
if out.read_bytes()!=content:raise RuntimeError("Input or archive changed")
print(len(paths),'files checked')
