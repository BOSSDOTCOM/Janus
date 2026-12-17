"""Prepare local test-only tools. Never overwrite a different file."""
from pathlib import Path
import sys,hashlib,zipfile,io,urllib.request
root=Path(__file__).resolve().parents[1]
out=root/'out'
def place(p,b):
 p.parent.mkdir(exist_ok=True,parents=True)
 if p.exists():
    if p.read_bytes()!=b:raise RuntimeError('different existing artifact '+str(p))
 else:
    with p.open('xb') as f:f.write(b)
def install(src,folder):
 with zipfile.ZipFile(src) as z:
    for item in z.infolist():
        if item.is_dir():continue
        dest=(folder/item.filename).resolve()
        if not dest.is_relative_to(folder.resolve()):raise ValueError(item.filename)
        place(dest,z.read(item))
def manager():
 f=out/'fc.zip'
 data=f.read_bytes() if f.exists() else urllib.request.urlopen('https://github.com/Disservin/fastchess/releases/download/v1.8.3-alpha/fastchess-windows-x86-64.zip',timeout=60).read()
 if hashlib.sha256(data).hexdigest()!='e4c66cceec4122d0638022da55e6841487a1dd9a4819685893749dbd7c645033':raise ValueError('manager archive')
 place(f,data)
 install(io.BytesIO(data),out/'fc')
if __name__=='__main__':
 install(root/'E12/dependencies/chess-1.11.2.zip',out/'ref12')
 install(root/'E12/dependencies/players.zip',out)
 if '--manager' in sys.argv:manager()
