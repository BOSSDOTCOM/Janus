from common16 import *
from match import run as play
fc='out/fc/fastchess-windows-x86-64/fastchess.exe'
def side16(m,label):
 return dict(name=label,cmd=player(m).relative_to(base).as_posix(),args=['option.Model=15'] if m=='H' else [])
def plan(series,m,k,book,n,tc='0.25+0.003',lanes=5):
 assert n%lanes==0 and len(book16(book))>=n
 players=[side16(m,'Janus'),side16(k,'Control')]
 file=f'E16/books/{book}.json'
 pins={str(Path(p)):sha(base/p) for p in [fc,file]+[q['cmd'] for q in players]}
 for i in range(lanes):
    cfg=dict(manager=fc,players=players,models=[m,k],limits=['tc='+tc],book=file,seed=16091+i,slice=[i*n//lanes,(i+1)*n//lanes],cpus=str(2*i+2),reverse=bool(i%2),concurrency=1,pins=pins)
    save('config/'+series+'-'+str(i)+'.json',cfg)
def start(name):
 jobs=[sp.Popen([sys.executable,'-B',__file__,'play',p.stem]) for p in sorted((loc/'config').glob(name+'-*.json'))]
 assert jobs and not any([j.wait() for j in jobs])
if __name__=='__main__':
 if sys.argv[1]=='play':
    k=sys.argv[2];play(load('config/'+k+'.json'),loc/'games'/k)
 elif sys.argv[1]=='dev':
    for k,n in [('solo',1),('pilot',5)]:
        plan(k,'H','BT','dev',6*n,lanes=n)
        start(k)
        x=sum([gameset(p)[0]['pairs'] for p in sorted((loc/'games').glob(k+'-*'))],[])
        print(k,st.variance([(a+b)/2 for a,b in x]),flush=True)
 else:
    for a in load('entrants.json')['series']:
        start(a)
