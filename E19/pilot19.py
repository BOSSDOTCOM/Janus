from base19 import *
from match import run as play
import play17,models
def unit(tag,j):
 f='E17/books/pilot.json'
 players=[play17.side17(m,n) for m,n in zip(['aShallow','H'],['Janus','Control'])]
 pins={str(Path(p)):sha(p) for p in [f,play17.fc,*[a['cmd'] for a in players]]}
 cfg=dict(manager=play17.fc,players=players,book=f,cpus=str(2*j+2),seed=19001+j,slice=[j*6,j*6+6],
     reverse=bool(j%2),concurrency=1,limits=['tc=0.5+0.006' if 'slow' in tag else 'tc=0.25+0.003'],pins=pins)
 play(cfg,R/'pilot'/tag/str(j))
if __name__=='__main__':
 if len(sys.argv)>1:unit(sys.argv[1],int(sys.argv[2]));sys.exit()
 t=now();print(stamp(),flush=True)
 parallel16([__file__,'slow'])
 elapsed=now()-t
 path=R/'pilot/slow'
 a=sum([gameset(p)[0]['pairs'] for p in sorted(path.iterdir())],[])
 y=[(u+v)/2 for u,v in a]
 print(len(y),elapsed,elapsed/6,stats.variance(y),Counter(y),sum(p.stat().st_size for p in path.rglob('*') if p.is_file()),flush=True)
