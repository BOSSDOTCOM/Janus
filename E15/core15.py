from pathlib import Path
import sys,time,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'E14'))
from lib import *
here=base/'E15'
def read(f):return json.loads((here/f).read_bytes())
def put(f,v):
 p=here/f;p.parent.mkdir(parents=True,exist_ok=True)
 raw=json.dumps(v,ensure_ascii=True,separators=(',',':')).encode()
 if p.exists():assert p.read_bytes()==raw,f
 else:
    with p.open('xb') as out:out.write(raw)
def sample(a):return read('data/'+a+'.json')['records_selected']
def stamp():
 import datetime
 return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sig(t):return [t['move'],[[v[k] for k in ['score','kind','pv','n','d']] for v in t['iters']]]
names14.update(J=8)
def command(m):
 if m=='J':return binary('H')
 if m=='SF':return sf
 if m in ('FR','FT','BR','BT','Flip','Parent'):return here/'bin'/f'{m}.exe'
 return binary(m)
def activate(c,m):
 if m in names14:use(c,m)
def side(m,label):
 args=['option.Threads=1','option.Hash=16','option.Skill Level=6'] if m=='SF' else (['option.Model='+str(names14[m])] if m in names14 else [])
 return dict(name=label,cmd=command(m).relative_to(base).as_posix(),args=args)
