from pathlib import Path
import json,sys,itertools,statistics as st,random,hashlib,os,subprocess as sp
home=Path(__file__).resolve().parent
base=home.parent
os.chdir(base)
sys.path.insert(0,str(base/'lab'))
from observe import Client,exe,pin,validate,chess,sha
import chess.engine
from report import gameset
sf=base/'out/sf/stockfish/stockfish-windows-x86-64-universal.exe'
exp=base/'out/e13/x.exe'
def data(name):return json.loads((home/name).read_bytes())
def write(name,v):
 p=home/name
 p.parent.mkdir(exist_ok=True,parents=True)
 z=json.dumps(v,ensure_ascii=True,indent=1).encode()
 if p.exists():assert p.read_bytes()==z,name
 else:p.write_bytes(z)
def board(path):
 b=chess.Board()
 for m in path:b.push_uci(m)
 return b
def pos(path):return 'startpos moves '+' '.join(path)
def query(c,path,limit):
 r=c.query(pos(path),limit)
 validate(board(path),r)
 return r
def teacher():
 assert sha(sf)=='45bc8e4969147db9c2eb533810637994619bff0eacc81ccfd9854394901bcbd0'
 e=chess.engine.SimpleEngine.popen_uci(str(sf))
 e.configure({'Threads':1,'Hash':16})
 return e
def label(e,b,n,m=None):
 e.configure({'Clear Hash':None})
 z=e.analyse(b,chess.engine.Limit(nodes=n),root_moves=[chess.Move.from_uci(m)] if m else None)
 return dict(cp=z['score'].relative.score(mate_score=10000),pv=[m.uci() for m in z['pv']],d=z['depth'],n=z['nodes'])
def rows(file):
 return [json.loads(l) for l in (home/file).read_text().splitlines()]
def record(file,r):
 with (home/file).open('a',encoding='ascii',newline='\n') as f:print(json.dumps(r,separators=(',',':')),file=f)
