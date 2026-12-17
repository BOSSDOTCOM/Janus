from core15 import *
from match import run
fc='out/fc/fastchess-windows-x86-64/fastchess.exe'
def plan(name,m,o,arm,lo,n,tc='0.25+0.003',lanes=5):
 assert n%lanes==0 and lo+n<=len(sample(arm))
 players=[side(m,'Janus'),side(o,'Control')]
 file='E15/data/'+arm+'.json'
 hashes={str(Path(p)):sha(base/p) for p in [fc,file]+[v['cmd'] for v in players]}
 for i in range(lanes):
    cfg=dict(manager=fc,players=players,models=[m,o],limits=['tc='+tc],book=file,seed=15109+i,slice=[lo+i*n//lanes,lo+(i+1)*n//lanes],cpus=str(2+2*i),reverse=bool(i%2),concurrency=1,pins=hashes)
    put(f'config/{name}-{i}.json',cfg)
def start(name):
 files=sorted((here/'config').glob(name+'-*.json'))
 assert files
 jobs=[sp.Popen([sys.executable,'-B',__file__,'worker',f.stem]) for f in files]
 assert [p.wait() for p in jobs]==[0]*len(files)
if __name__=='__main__':
 if sys.argv[1]=='worker':
    k=sys.argv[2];run(read('config/'+k+'.json'),here/'games'/k)
 elif sys.argv[1]=='pilot':
    plan('solo','H','C','pilot',0,4,lanes=1)
    plan('pilot','H','C','pilot',0,20)
    for n in ('solo','pilot'):start(n)
 elif sys.argv[1]=='lock':
    plan('HC','H','C','hc',0,1650)
    plan('slow','H','C','transfer',0,100,'0.5+0.006')
    plan('cross','H','C','transfer',0,100)
    plan('common','H','J','transfer',100,50)
    for m in 'HC':plan(m+'sf',m,'SF','transfer',150,30,'0.4+0.005')
 else:
    for n in sys.argv[1:]:start(n)
