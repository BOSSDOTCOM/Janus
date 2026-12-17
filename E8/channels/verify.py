"""Check channel study inputs, scripts and generated records."""
from pathlib import Path
import sys,hashlib
files='../../engine/board.h ../../engine/search.h ../../engine/tactical.h ../../E7/experiment.h ../data/train.txt ../raw/anchors.csv Protocol.md prepare.py channel.cpp results.csv summarize.py attribution.csv summary.txt sensitivity.py sensitivity.txt verify.py'.split()
out=Path('SHA256SUMS')
manifest=''.join(hashlib.sha256(Path(k).read_bytes()).hexdigest()+'  '+k+'\n' for k in files).encode('ascii')
if '--record' in sys.argv and not out.exists():out.write_bytes(manifest)
if out.read_bytes()!=manifest:raise RuntimeError("one or more inputs have changed")
print('verified',len(files),'files')
