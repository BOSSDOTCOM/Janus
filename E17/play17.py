from core import *
from match import run as play
fc='out/fc/fastchess-windows-x86-64/fastchess.exe'
def side17(m,n):
 return dict(name=n,cmd=player17(m).relative_to(base).as_posix(),args=['option.Model=15'] if m=='H' else (['option.Model=8'] if m=='C' else []))
def setup(name,m,k,book,offset,n,j=0,slow=False):
 players=[side17(m,'Janus'),side17(k,'Control')];file=f'E17/books/{book}.json'
 assert offset+n<=len(book17(book)) and n%5==0
 pins={str(Path(f)):sha(f) for f in [fc,file]+[p['cmd'] for p in players]}
 for lane in range(5):
    i=offset+lane*n//5
    cfg=dict(manager=fc,players=players,models=[m,k],book=file,cpus=str(2*lane+2),seed=17131+5*j+lane,slice=[i,i+n//5],
     reverse=bool((lane+j)%2),concurrency=1,limits=['tc=0.5+0.006' if slow else 'tc=0.25+0.003'],pins=pins)
    put(f'config/{name}-{lane}.json',cfg)
def launch(k):
 print(stamp(),k,flush=True)
 parallel16([__file__,'lane',k])
if __name__=='__main__':
 if sys.argv[1]=='lane':
    name=sys.argv[2]+'-'+sys.argv[3];play(read17('config/'+name+'.json'),root17/'games'/name)
 elif sys.argv[1]=='pilot':
    setup('dev','H','C','pilot',0,30)
    launch('dev')
    v=sum([gameset(p)[0]['pairs'] for p in sorted((root17/'games').glob('dev-*'))],[])
    print('pilot variance',st.variance([(a+b)/2 for a,b in v]))
 else:
    for k in read17('entrants.json')['schedule']:launch(k)
    print(stamp(),'finished')
