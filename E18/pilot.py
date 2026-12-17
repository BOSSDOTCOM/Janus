from train import *
from match import run as play
import play17,models
def unit(tag,j):
 f='E17/books/pilot.json'
 players=[play17.side17(m,n) for m,n in zip(['aShallow','H'],['Janus','Control'])]
 pins={str(Path(p)):sha(p) for p in [f,play17.fc,*[a['cmd'] for a in players]]}
 cfg=dict(manager=play17.fc,players=players,book=f,cpus=str(2*j+2),seed=18001+j,slice=[j*6,j*6+6],
     reverse=bool(j%2),concurrency=1,limits=['tc=0.5+0.006' if 'slow' in tag else 'tc=0.25+0.003'],pins=pins)
 play(cfg,root18/'pilot'/tag/str(j))
if __name__=='__main__':
 if len(sys.argv)>1:unit(sys.argv[1],int(sys.argv[2]));sys.exit()
 print(stamp(),flush=True)
 t=now();launch([['pilot',a,k,j] for a,k,j in [('a','Shallow',2),('b','Stable',4),('c','Deep',6),('b','Shallow',8)]])
 for a,k in [('a','Shallow'),('b','Stable'),('c','Deep'),('b','Shallow')]:
    rows,fs=packed('pilot',a,k)
    print(a,k,fs[-1],(root18/path18('pilot',a,k)).stat().st_size,flush=True)
 t=now()
 X=[dict(B=z['r']['B'],target=z['target'],ok=True) for z in rows if z.get('ok')]
 print('30k fit',collect.fit((X*300)[:30000]),now()-t,flush=True)
 cc=models.cc
 cc.out=base/'out/pilot18';cc.here=cc.out
 cc.emit(cc.out/'one',fs[-1]['w'])
 for b in [False,True]:
    t=now();print('build',b,cc.compile_one(('one',b)),now()-t,flush=True)
 for tag in ['solo-slow','fast','slow','solo-fast']:
    t=now();N=1 if 'solo' in tag else 5
    q=[sp.Popen([sys.executable,'-B',__file__,tag,str(j)]) for j in range(N)]
    assert all(p.wait()==0 for p in q)
    elapsed=now()-t
    path=root18/'pilot'/tag
    a=sum([gameset(p)[0]['pairs'] for p in sorted(path.iterdir())],[])
    y=[(u+v)/2 for u,v in a]
    print(tag,len(y),elapsed,elapsed/6,st.variance(y),Counter(y),sum(p.stat().st_size for p in path.rglob('*') if p.is_file()),flush=True)
 print(stamp(),flush=True)
