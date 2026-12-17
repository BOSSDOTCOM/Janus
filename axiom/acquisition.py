"""Cost-labelled, low-capacity batch policy induction. No external ML runtime."""
from pathlib import Path
import math,json,csv,sys,time,statistics as st
keys="depth men pawns check material legal captures queen absScore shift changed nodes gen cut firstRate ttRate spread tipCapture".split()
def pairs(p):
    data={}
    for row in csv.DictReader(open(p)):
        data.setdefault(row['game'],{})[row['method']]=row
    for game,arms in data.items():
        s=arms['skip'];b=arms['buy']
        assert all(s[k]==b[k] for k in keys+['score','prefix','token','e','d','group'])
        number=lambda x,k:int(x[k])
        cost=number(s,'total');other=number(b,'total');gain=cost-other
        yield dict(arm=s['arm'],game=game,group=s['group'],eval=int(s['e']),**{k:int(s[k]) for k in keys},
                   prefix=int(s['prefix']),skip=cost,buy=other,acquisition=int(b['acquire']),gain=gain,
                   positive=int(gain>0),gross=gain+int(b['acquire']),score=int(s['score']),skipKey=int(s['key']),buyKey=int(b['key']),
                   priorWrong=int(s['key']!=b['key']),token=s['token'])
def target(z,task):
    if task=='incidence':return z['positive']
    if task=='effort':return math.log(z['skip'])
    if task=='fraction':return z['gain']/z['skip']
    if task=='gain':return z['gain']
    if task=='gross':return z['gross']/z['skip']
    raise ValueError(task)
def fit(rows,task,depth,minimum):
    # Exhaust all distinct splits. Greedy squared-error reduction, no random ties.
    nodes=[]
    def rec(items,h):
        index=len(nodes);y=[target(r,task) for r in items];s=sum(y)
        n=len(y);best=1e-10;split=None
        nodes.append(dict(n=n,mean=s/n,net=sum(x['gain'] for x in items)/n,win=sum(x['positive'] for x in items)/n))
        if h:
            for key in keys:
                ordered=sorted(zip([r[key] for r in items],y))
                a=0
                for i,(u,b) in enumerate(ordered,1):
                    a+=b
                    if minimum<=i<=n-minimum and u!=ordered[i][0]:
                        v=a*a/i+(s-a)**2/(n-i)-s*s/n
                        if v>best:best=v;split=key,u
        if split:
            k,t=split
            nodes[index].update(key=k,threshold=t,left=rec([r for r in items if r[k]<=t],h-1),right=rec([r for r in items if r[k]>t],h-1))
        return index
    rec(rows,depth)
    return nodes
def leaf(nodes,x):
    v=nodes[0]
    while 'key' in v:v=nodes[v['left' if x[v['key']]<=v['threshold'] else 'right']]
    return v
def save(name,rows):
    with open(name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def learn(source,dest):
    t=time.perf_counter()
    train=[r for d in [3,4,5] for r in pairs(source/f'train{d}.csv')]
    dev=[r for d in [3,4,5] for r in pairs(source/f'dev{d}.csv')]
    save(dest/'training.csv',train);save(dest/'development.csv',dev)
    candidates=[];log=[]
    for task in ['gain','fraction','incidence']:
        for depth in (1,2,3,4):
            for minimum in (8,20):
                tree=fit(train,task,depth,minimum)
                for decision in ['mean','net']:
                    def act(x):
                        val=leaf(tree,x)
                        return val[decision]>(.5 if task=='incidence' and decision=='mean' else 0.)
                    fraction=sum(map(act,train))/len(train)
                    effects=[]
                    for d in [3,4,5]:
                        rows=[r for r in dev if r['depth']==d]
                        effects.append(sum(x['gain']*act(x) for x in rows)/sum(x['skip'] for x in rows))
                    value=st.mean(effects)
                    log.append(dict(target=task,criterion=decision,depth=depth,minimum=minimum,size=len(tree),frequency=fraction,
                        dev3=effects[0],dev4=effects[1],dev5=effects[2],objective=value))
                    # Evaluate an active model even when the rational fallback is never buy.
                    if .025<=fraction<=.75:
                        candidates.append((value,-len(tree),-len(log),tree,act))
    save(dest/'candidates.csv',log)
    value,_,idx,tree,_=max(candidates,key=lambda x:x[:3])
    chosen=log[-idx-1];print('best active',chosen,'fallback',value<=0)
    for node in tree:
        if 'key' not in node:node['act']=int(node[chosen['criterion']]>(.5 if chosen['target']=='incidence' and chosen['criterion']=='mean' else 0.))
    rate=round(1000*sum(leaf(tree,x)['act'] for x in dev)/len(dev))
    # Rate matched to development. Exact-rate random controls evaluated offline.
    with (dest/'policy.txt').open('w') as f:
        print(rate,file=f)
        for z in tree:
            if 'key' in z:print(keys.index(z['key']),z['threshold'],z['left'],z['right'],file=f)
            else:print(-1,0,z['act'],0,file=f)
    model=dict(chosen=chosen,nodes=tree,rate=rate,rankers={k:fit(train,k,4,12) for k in ['gain','fraction','incidence','effort','gross']})
    (dest/'model.json').write_text(json.dumps(model,indent=2))
    print('fit and file seconds',time.perf_counter()-t)
if __name__=='__main__':
    dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
    learn(Path(sys.argv[1]),dest)
