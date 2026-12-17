from pathlib import Path
import sys,json
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'lab'))
from match import run,sha
manager='out/fc/fastchess-windows-x86-64/fastchess.exe'
exe='release/Janus-0.1/janus-native.exe'
def setup(name,op,lo,n,limit,opts=[],flags=[],reverse=False,c=1):
 other={'Vice':'out/vice.exe','BBC':'out/bbc.exe'}.get(op,exe)
 if op=='Vice':flags=['option.Threads=1','option.Hash=16']
 cfg=dict(manager=manager,book='E12/openings.json',seed=12003,cpus='4,6,8' if c>1 else '4',concurrency=c,reverse=reverse,limits=limit.split(),players=[dict(cmd=exe,name='Janus',args=opts),dict(cmd=other,name=op,args=flags)],slice=[lo,lo+n])
 cfg['pins']={str(Path(p)):sha(root/p) for p in [manager,cfg['book'],exe,other]}
 path=root/'E12/config'/f'{name}.json'
 path.parent.mkdir(exist_ok=True)
 if path.exists():assert json.loads(path.read_text())==cfg
 else:
    with path.open('x') as z:json.dump(cfg,z,indent=1)
 return cfg
if __name__=='__main__':
 for op in ['Vice','BBC']:
    run(setup(op,op,0,5,'tc=inf depth=4'),root/'E12/pilot'/op)
