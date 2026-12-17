from base19 import *
from match import run as play
def side19(m,n):
 return dict(name=n,cmd=binary(m).relative_to(base).as_posix(),args=['option.Model=15'] if m=='H' else [])
pairs={'primary':['Revisit','Fresh'],'conditional':['Revisit','H']}
def schedule():
 rng=random.Random(190184);matrix=[]
 for k in pairs:
    for offset in [0,100]:
        group=read19('selection.json')['fits'];rng.shuffle(group)
        matrix.extend((a,k,offset,100) for a in group)
 assert sum(t[-1] for t in matrix)==9600
 return matrix
def prepare(rebuild=False):
 ids=read19('map.json');out={}
 for j,(a,k,offset,n) in enumerate(schedule()):
    models=[ids[a].get(t,t) for t in pairs[k]]
    name='w%03d'%j
    file='E19/books/'+('m' if k=='primary' else 's')+a+'.json'
    players=[side19(m,t) for m,t in zip(models,['Janus','Control'])]
    pins={str(Path(f)):sha(f) if Path(f).exists() else get('pins.json')[str(Path(f))] for f in [fc,file]+[p['cmd'] for p in players]}
    alias=models[0]==models[1]
    out[name]=dict(fit=a,contrast=k,models=models,start=offset,n=n,alias=alias)
    for lane in range(5):
        i=offset+lane*20
        cfg=dict(manager=fc,players=players,models=models,book=file,cpus=str(2*lane+2),seed=19300+5*j+lane,slice=[i,i+n//5],
         reverse=bool((lane+j)%2),concurrency=1,limits=['tc=0.5+0.006'],pins=pins)
        save19(f'config/{name}-{lane}.json',cfg)
 save19('entrants.json',out)

def launch(kind):
 z=read19('entrants.json');completed=0
 if kind=='conditional':assert read19('gate.json')['run']
 for name,v in z.items():
    if kind!=v['contrast']:continue
    t=now()
    print(stamp(),'start',name,v['contrast'],flush=True)
    parallel16([__file__,'lane',name])
    completed+=2*v['n'];print(stamp(),name,round(now()-t,3),completed,'/9600',flush=True)
if __name__=='__main__':
 if sys.argv[1]=='lane':
    name=sys.argv[2]+'-'+sys.argv[3];play(read19('config/'+name+'.json'),R/'games'/name)
 elif sys.argv[1]=='plan':prepare()
 else:launch(sys.argv[1])
