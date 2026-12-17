"""Shared E20 paths, fixed build flags, checked immutable writes."""
from pathlib import Path
import sys,time,os,hashlib,json,math,random,statistics as stats,subprocess as sp,platform,datetime as dt
from contextlib import ExitStack
from collections import Counter,defaultdict
R=Path(__file__).resolve().parent
root=R.parent
os.chdir(root)
O=root/'out/e20'
O.mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/d) for d in ['lab','out/ref12','E15','E13']]
import chess
from observe import Client,pin,validate
import match
H=root/'E14/bin/new.exe'
S=root/'out/sf/stockfish/stockfish-windows-x86-64-universal.exe'
FC=root/'out/fc/fastchess-windows-x86-64/fastchess.exe'
ARMS=['H','Additive','Neural']
FLAGS=['-std=gnu++20','-O3','-ffp-contract=off','-Wall','-Wextra','-static','-Wl,--no-insert-timestamp,--stack,16777216','-Iengine/v01','-IE20']
clock=time.perf_counter
def utc():return dt.datetime.now(dt.timezone.utc).isoformat(timespec='milliseconds')
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def enc(o):return json.dumps(o,separators=(',',':'),allow_nan=False).encode()
def obj(p):return json.loads((R/p).read_bytes())
def put(p,data):
 p=R/p
 p.parent.mkdir(parents=True,exist_ok=True)
 data=data if isinstance(data,bytes) else enc(data)
 if p.exists():
    assert sha(p)==hashlib.sha256(data).hexdigest(),p
 else:
    t=p.with_name(p.name+'.writing')
    with t.open('xb') as f:f.write(data)
    t.rename(p)
def pinned():
 d=obj('../E19/preflight.json')['pins']
 for k,x in d.items():assert sha(k)==x,k
 return d
def build(input,output,*args,portable=False):
 cmd=['clang++',*FLAGS,'-DCORE_PORTABLE' if portable else '-march=native',str(input),*args,'-o',str(output)]
 sp.run(cmd,check=True)
 return sha(output)
def position(path):return 'startpos'+(' moves '+' '.join(path) if path else '')
def board(path):
 b=chess.Board()
 for m in path:b.push_uci(m)
 return b
def ask(c,path,go):
 z=c.query(position(path),go)
 validate(board(path),z)
 return z
def sig(z):
 return [z['move'],[[v[k] for k in ['d','kind','score','n','pv']] for v in z['iters']]]
def anchor(stack):
 c=stack.enter_context(Client(H))
 c.set(Model=15)
 return c
def catalog():
 return {f.relative_to(R).as_posix():sha(f) for f in sorted(R.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f.relative_to(R).as_posix() not in ('manifest.json','ledger.json','Progress.md')}
def lock(tag):
 z=catalog()
 for f in R.glob('lock-*.json'):
    for k,x in obj(f)['entries'].items():assert z[k]==x,k
 if tag=='verify':
    assert z==obj('manifest.json')
    print('PASS',len(z),'E20 files, locks included')
 elif tag=='seal':
    (R/'manifest.json').write_bytes(enc(z))
 else:
    assert not any(k.endswith(('.part','.writing')) for k in z)
    # Protocol and inputs bind at pilot. Unfrozen engineering files are still preserved at that commit.
    z.pop('README.md',None)
    if tag=='pilot':
        z={k:v for k,v in z.items() if k.startswith(('smoke/','data/','corpora/','Mandate.','Pilot.md','Data.md','anchor.json','inherited.log','pilot-notes.md','Plan.md','sources20.py','reservoir.py','pick.cpp','legacy20.py'))}
    put('lock-'+tag+'.json',dict(time=utc(),head=sp.check_output(['git','rev-parse','HEAD'],text=True).strip(),entries=z))
    print(tag,len(z))
if __name__=='__main__':lock(sys.argv[1])
