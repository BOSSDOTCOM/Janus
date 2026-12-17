from arena18 import *
from contrasts import regret,pos,loss
def names18(a):return sorted(list(rd('models.json'))+['H'])
def probe(a,j):
 pin(j*2+2)
 main=names18(a)
 rng=random.Random(1792+j)
 alias=rd('aliases.json')|dict(H='H')
 unique=sorted(set(alias[m] for m in main))
 pool=rng.sample(unique,len(unique))
 sample=book18(a);val=a=='val'
 data={i:dict(game=r['game'],q={},ordinary=0.) for i,r in enumerate(sample) if i%5==j}
 # Bound simultaneous processes. Randomize wave order by lane and engine order by root.
 for start in range(0,len(pool),24):
    ms=pool[start:start+24]
    with ExitStack() as s:
        cl={m:open18(s,m) for m in ms}
        for i,v in data.items():
            t=now();path=sample[i]['moves']
            for m in rng.sample(ms,len(ms)):
                v['q'][m]={'20':query(cl[m],path,'movetime 20')}
            v['ordinary']+=now()-t
 with teacher() as e:
    for i,v in data.items():
        v['q']={m:v['q'][alias[m]] for m in main}
        b=board(sample[i]['moves'])
        moves={r['20']['move'] for r in v['q'].values()}
        t=now()
        v['labels']=forced(e,b,moves,[60000,180000] if not val and i%6==0 else [60000])
        v['teacher']=now()-t
        write18(f'probe/{a}/{i:03}.json',v)
def obs18(a):return [rd(f'probe/{a}/{i:03}.json') for i in range(len(book18(a)))]

if __name__=='__main__':
 if sys.argv[1]=='lane':probe(sys.argv[2],int(sys.argv[3]))
 else:
    for a in sys.argv[1:]:
        print(stamp(),a,flush=True);parallel16([__file__,'lane',a])
    print(stamp(),'complete')
