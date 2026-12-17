from pathlib import Path
import sys
loc=Path(__file__).resolve().parent
sys.path.insert(0,str(loc.parent/'E15'))
from measure import *
from features import names
from collections import Counter,defaultdict
sys.path.insert(0,str(loc))
assert __debug__
def load(f):return json.loads((loc/f).read_bytes())
def save(f,x):
 dest=loc/f;dest.parent.mkdir(parents=True,exist_ok=True)
 data=json.dumps(x,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
 if dest.exists():assert dest.read_bytes()==data,f
 else:
    p=dest.with_suffix('.part')
    with p.open('xb') as t:t.write(data)
    p.rename(dest)
def book16(k):return load(f'books/{k}.json')['records_selected']
def player(m):return command(m) if m in ('H','D','C','K','A','BT') else loc/'bin'/(m+'.exe')
def client(m,stack):
 c=stack.enter_context(Client(player(m)));activate(c,m);c.query('startpos','depth 3')
 return c
def parallel16(cmd,n=5):
 t=time.monotonic()
 jobs=[sp.Popen([sys.executable,'-B',*cmd,str(j)]) for j in range(n)]
 rc=[j.wait() for j in jobs]
 print(cmd,round(time.monotonic()-t,3),rc,flush=True)
 assert not any(rc)
def run(cmd):
 print(stamp(),cmd,flush=True)
 t=time.monotonic()
 sp.run([sys.executable,'-B','E16/'+cmd.split()[0],*cmd.split()[1:]],check=True)
 print('seconds',time.monotonic()-t,flush=True)
