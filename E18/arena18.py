from lab18 import *
from match import run as play
fc='out/fc/fastchess-windows-x86-64/fastchess.exe'
def player18(m):return player17(m) if m=='H' else root18/'bin'/(m+'.exe')
def open18(s,m):
 c=s.enter_context(Client(player18(m)));activate(c,m);c.query('startpos','depth 3');return c
def side18(m,n):
 return dict(name=n,cmd=player18(m).relative_to(base).as_posix(),args=['option.Model=15'] if m=='H' else [])
pairs={'parent':['Shallow60','H'],'screen':['Shallow60','Stable60'],'bridge':['Shallow60','H'],
       'more':['Shallow900','Shallow60'],'deep1':['Shallow60','Deep60'],'deep15':['Shallow900','Deep900'],
       'stable1':['Shallow60','Stable60'],'stable15':['Shallow900','Stable900']}
def schedule():
 rng=random.Random(180184);s=rd('selection.json')
 order=rng.sample(s['fits'],16);matrix=[]
 for first in range(2):
    group=order[first*8:first*8+8]
    section=[(a,'bridge',0,50) for a in group]
    matrix+=section
    if first:break
    for r in range(4):
        part=[]
        for j,a in enumerate(order):
            k=['parent','screen'][(j+r)%2];part.append((a,k,r//2*100,100))
        rng.shuffle(part);matrix+=part
 long=s['long']
 for t in range(5):
    group=[(a,list(pairs)[3+(j+t)%5],0,100) for j,a in enumerate(long)]
    rng.shuffle(group);matrix+=group
 assert sum(t[-1] for t in matrix)==9200
 return matrix
def prepare(rebuild=False):
 ids=rd('map.json');out={}
 for j,(a,k,offset,n) in enumerate(schedule()):
    models=[ids[a].get(t,t) for t in pairs[k]]
    name='w%03d'%j
    file='E18/books/'+('s' if k in list(pairs)[3:] else 'm')+a+'.json'
    players=[side18(m,t) for m,t in zip(models,['Janus','Control'])]
    pins={str(Path(f)):sha(f) if Path(f).exists() else get('pins.json')[str(Path(f))] for f in [fc,file]+[p['cmd'] for p in players]}
    alias=models[0]==models[1]
    out[name]=dict(fit=a,contrast=k,models=models,start=offset,n=n,alias=alias)
    for lane in range(5):
        i=offset+lane*20
        cfg=dict(manager=fc,players=players,models=models,book=file,cpus=str(2*lane+2),seed=18300+5*j+lane,slice=[i,i+n//5],
         reverse=bool((lane+j)%2),concurrency=1,limits=['tc=0.25+0.003' if k=='bridge' else 'tc=0.5+0.006'],pins=pins)
        write18(f'config/{name}-{lane}.json',cfg)
 write18('entrants.json',out)
def launch():
 z=rd('entrants.json');completed=0
 for name,v in z.items():
    if v['alias']:
        print('identical',name,flush=True);continue
    t=now()
    print(stamp(),'start',name,v['contrast'],flush=True)
    parallel16([__file__,'lane',name])
    completed+=2*v['n'];print(stamp(),name,round(now()-t,3),completed,'/18400',flush=True)
if __name__=='__main__':
 if sys.argv[1]=='lane':
    name=sys.argv[2]+'-'+sys.argv[3];play(rd('config/'+name+'.json'),root18/'games'/name)
 elif sys.argv[1]=='plan':prepare()
 elif sys.argv[1]=='run':launch()
