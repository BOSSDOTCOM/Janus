"""Vectorization control on the historical E3 pilot in an isolated copy."""
import shutil,tempfile,subprocess,sys
from pathlib import Path
here=Path.cwd()
with tempfile.TemporaryDirectory() as tmp:
    for n in ('pilot.cpp','primary.json'):shutil.copy2('../E3/'+n,tmp)
    s=Path('../E3/pilot.py').read_text()
    assert s.count("'-march=native'")==1
    Path(tmp,'pilot.py').write_text(s.replace("'-march=native'","'-march=native','-fno-vectorize','-fno-slp-vectorize'"))
    subprocess.run([sys.executable,'pilot.py',here/'novec'],cwd=tmp,check=True,timeout=60)
