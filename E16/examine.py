from student import *
from contrasts import loss
import arena16 as arena
nominations=['Frozen','More','Full','Axiom',simple]
def probe(a,j):
 pin(j*2+2)
 val=a=='val'
 idx=load('map.json')
 main=set(idx['a'][k] for k in nominations)
 if not val:
    main.update(['H']+[idx[g][k] for g in 'bc' for k in nominations])
 players=sorted(main if val else set(load('models.json'))|main)
 with ExitStack() as stack,teacher() as e:
    agents={m:client(m,stack) for m in players}
    for i,t in enumerate(book16(a)):
        f=f'probe/{a}/{i:03}.json'
        if i%5!=j or (loc/f).exists():continue
        t0=time.perf_counter();path=t['moves'];b=board(path)
        rng=random.Random(1632+i);order=rng.sample(players,len(players))
        q={m:{} for m in players};moves=set()
        for k,lim in [('20','movetime 20')] if val else [('3','depth 3'),('20','movetime 20'),('4','depth 4'),('8','movetime 8')]:
            for m in order:
                if k in ['8','4'] and m not in main:continue
                z=query(agents[m],path,lim)
                q[m][k]=z;moves.add(z['move'])
            order.reverse()
        detail={}
        if not val:
            pair0=pair(agents['H'],b,path)
            mm=[z['move'] for z in pair0]
            moves.update(mm)
            detail=dict(selected=pair0,forced={m:[query(agents[m],path,'depth 3 searchmoves '+u) for u in mm] for m in sorted(main)})
        t1=time.perf_counter()
        lab=forced(e,b,moves,[60000,150000] if not val and i%6==0 else [60000])
        save(f,dict(game=t['game'],q=q,labels=lab,ordinary=t1-t0,teacher=time.perf_counter()-t1,**detail))
def observations(a):
 return [load(f'probe/{a}/{i:03}.json') for i in range(len(book16(a)))]
def nominate():
 idx=load('map.json')['a'];a=load('training/a.json')['results']
 val=observations('val')
 devcost=sum(r['ms']+r.get('labelms',0) for r in allrows('policy'))+3817.361
 v={}
 for k in nominations:
    p=idx[k];r=a[k]
    cost=sum(r.get(j,0) for j in ['ms','compile','queries','startup','extra'])-a['Frozen']['ms']+(devcost/100 if k in [simple,'Axiom'] else 0)
    y=st.mean(loss(z,z['q'][p]['20']['move']) for z in val)
    v[k]=[y+cost*.0001,cost,y]
 choice=min(nominations,key=lambda k:(v[k][0],v[k][1]))
 print(v,choice)
 return choice,v
def plan():
 candidate,criteria=nominate()
 idx=load('map.json')['a']
 matches=dict(update=[idx['Full'],idx['Frozen']],adapt=[idx['Axiom'],idx[simple]],parent=[idx[candidate],'H'])
 active={};allocation={};skipped={}
 weights=load('models.json')|dict(H=prior)
 for name,(m,k) in matches.items():
    if weights[m]==weights[k] or sorted([m,k]) in [sorted(x) for x in active.values()]:
        skipped[name]=[m,k];continue
    active[name]=[m,k]
 order=[];names0=list(active)
 for chunk in range(3):
    for name in (names0[chunk:]+names0[:chunk] if chunk<len(names0) else names0):
        key=name+str(chunk);order.append(key)
        m,k=active[name];players=[arena.side16(m,'Janus'),arena.side16(k,'Control')]
        fb='E16/books/match.json'
        pins={str(Path(p)):sha(base/p) for p in [arena.fc,fb]+[q['cmd'] for q in players]}
        for j in range(5):
            start=450*chunk+90*j
            cfg=dict(manager=arena.fc,players=players,models=[m,k],limits=['tc=0.25+0.003'],book=fb,seed=16091+j+chunk*5,slice=[start,start+90],cpus=str(2*j+2),reverse=bool((j+chunk)%2),concurrency=1,pins=pins)
            save('config/'+key+'-'+str(j)+'.json',cfg)
        allocation.setdefault(name,[]).append(key)
 if idx[candidate]!='H':
    arena.plan('slow',idx[candidate],'H','slow',120,'0.5+0.006')
    order.append('slow');allocation['slow']=['slow']
 save('entrants.json',dict(candidate=candidate,criteria=criteria,simple=simple,matches=matches,skipped=skipped,series=order,blocks=allocation))
if __name__=='__main__':
 if sys.argv[1]=='lane':probe(sys.argv[2],int(sys.argv[3]))
 else:
    for a in sys.argv[1:]:
        if a=='plan':plan()
        else:parallel16([__file__,'lane',a])
