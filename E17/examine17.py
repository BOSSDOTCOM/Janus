from collect17 import *
from contrasts import loss
import play17 as arena
def names17(a):
 idx=read17('map.json')
 return sorted((set(idx[g][k] for g in 'abc' for k in arms) if a=='val' else set(read17('models.json')))|{'H'})
def probe(a,j):
 pin(j*2+2)
 main=names17(a)
 rng=random.Random(1792+j)
 alias=read17('aliases.json')|dict(H='H')
 unique=sorted(set(alias[m] for m in main))
 pool=rng.sample(unique,len(unique))
 sample=book17(a);val=a=='val'
 data={i:dict(game=r['game'],q={},ordinary=0.) for i,r in enumerate(sample) if i%5==j}
 # Bound simultaneous processes. Randomize wave order by lane and engine order by root.
 for start in range(0,len(pool),24):
    ms=pool[start:start+24]
    with ExitStack() as s:
        cl={m:open17(s,m) for m in ms}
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
        put(f'probe/{a}/{i:03}.json',v)
def obs17(a):return [read17(f'probe/{a}/{i:03}.json') for i in range(len(book17(a)))]
def plan(rebuild=False):
 idx=read17('map.json');val=obs17('val')
 metrics={k:st.mean(loss(v,v['q'][idx[g][k]]['20']['move']) for v in val for g in 'abc') for k in arms}
 def best(choices):return min(choices,key=lambda x:(metrics[x],x))
 matches=dict(depth=['Shallow','Deep'],learned=['Axiom',best(arms[4:6])],screen=[best(arms[4:]),best(arms[:4])],parent=[best(arms),'H'])
 schedule=[];blocks=defaultdict(list);players={};dropped={}
 fixed=[]
 for k,x in matches.items():
    if any(set(x)==set(y) for y in fixed):dropped[k]=x
    else:fixed.append(x)
 active=[k for k in matches if k not in dropped]
 for j,g in enumerate('abc'):
    for k in active[j:]+active[:j]:
        y=[idx[g].get(q,q) for q in matches[k]]
        assert y[0]!=y[1],(g,k,y)
        label=k+g;blocks[k].append(label);players[label]=y
        if not rebuild:arena.setup(label,*y,'match',500*j,500,len(schedule))
        schedule.append(label)
 for j,g in enumerate('abc'):
    y=[idx[g][best(arms)],'H']
    label='slow'+g;blocks['slow'].append(label);players[label]=y
    if not rebuild:arena.setup(label,*y,'slow',50*j,50,len(schedule),True)
    schedule.append(label)
 print('validation',metrics,matches,'schedule',schedule,flush=True)
 put('entrants.json',dict(criteria=metrics,matches=matches,dropped=dropped,players=players,schedule=schedule,blocks=blocks))
if __name__=='__main__':
 if sys.argv[1]=='lane':probe(sys.argv[2],int(sys.argv[3]))
 else:
    for a in sys.argv[1:]:
        if a in ('plan','rebuild'):plan(a=='rebuild')
        else:parallel16([__file__,'lane',a])
