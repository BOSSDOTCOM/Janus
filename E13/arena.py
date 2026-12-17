from common import *
from match import run
manager='out/fc/fastchess-windows-x86-64/fastchess.exe'
def cfg(arm,lo,n,model,opp,limit,seed=1311):
 def side(e,label):
    cmd=sf if e=='SF' else (exe if e=='A' else exp)
    args=['option.Threads=1','option.Hash=16','option.Skill Level=0'] if e=='SF' else ([] if e=='A' else ['option.Model='+str(e)])
    return dict(cmd=cmd.relative_to(base).as_posix(),name=label,args=args)
 players=[side(model,'Janus'),side(opp,'Control')]
 book='E13/'+arm+'.json'
 paths=[manager,book]+[p['cmd'] for p in players]
 return dict(manager=manager,players=players,limits=limit.split(),book=book,seed=seed,slice=[lo,lo+n],cpus='4',concurrency=1,pins={str(Path(p)):sha(base/p) for p in paths})
def play(name,x):
 write('config/'+name+'.json',x)
 run(x,home/'games'/name)
if __name__=='__main__':
 if '--pilot' in sys.argv:
    play('clone',cfg('dev',0,4,7,'A','tc=inf nodes=3000'))
    play('pilot',cfg('dev',4,10,10,'A','tc=0.25+0.003'))
    play('qualify',cfg('dev',14,4,'A','SF','tc=0.4+0.005'))
 else:
    for name in sys.argv[1:]:run(data('config/'+name+'.json'),home/'games'/name)
