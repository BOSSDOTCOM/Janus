from lib import *
from match import run
import time
manager='out/fc/fastchess-windows-x86-64/fastchess.exe'
def plan(name,m,o,arm,i,n,tc,lanes=4):
 assert n%lanes==0 and i+n<=len(book(arm))
 def side(m,label):
    f=sf if m=='SF' else binary(m)
    args=['option.Threads=1','option.Hash=16','option.Skill Level=6'] if m=='SF' else ([] if m=='A' else ['option.Model='+str(names14[m])])
    return dict(cmd=f.relative_to(base).as_posix(),name=label,args=args)
 players=[side(m,'Janus'),side(o,'Control')]
 file='E14/'+arm+'.json'
 paths=[manager,file]+[p['cmd'] for p in players]
 for k in range(lanes):
    x=dict(manager=manager,players=players,limits=tc.split(),book=file,seed=1417+k,slice=[i+k*n//lanes,i+(k+1)*n//lanes],cpus=str(2*k+2),reverse=bool(k%2),concurrency=1,pins={str(Path(p)):sha(base/p) for p in paths})
    save(f'config/{name}-{k}.json',x)
if __name__=='__main__':
 if sys.argv[1]=='pilot-plan':
    plan('solo','D','C','pilot',0,6,'tc=0.25+0.003',1)
    plan('cross','D','C','pilot',0,24,'tc=0.25+0.003')
    plan('external','C','SF','pilot',24,8,'tc=0.4+0.005')
 elif sys.argv[1]=='worker':
    k=sys.argv[2]
    run(get('config/'+k+'.json'),root14/'games'/k)
 else:
    for name in sys.argv[1:]:
        files=sorted((root14/'config').glob(name+'-*.json'))
        assert files
        jobs=[sp.Popen([sys.executable,'-B',__file__,'worker',f.stem]) for f in files]
        assert [p.wait() for p in jobs]==[0]*len(files)
