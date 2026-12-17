"""Exact expected abstract costs over the declared distributions, not CPU time."""
import json,csv,sys
from collections import defaultdict
from pathlib import Path

def step(x,e):
    if e<12:
        a=2*(e//4)
        return x & ~(3<<a) | ((e%4)<<a)
    if e==12:
        if x&3 and x&48:return (x & ~51) | ((x&3)<<4)
        return None
    return [x^64,(x&~64)|((x>>1)&64),x&~128,x|128,x^256][e-13]

def beams(x):
    a,b,c=x&3,(x>>2)&3,(x>>4)&3
    gate=2+(x>>6&1)
    return int((a or c)==gate),int((b or c)==gate)

def batch():
    main=json.load(open('primary.json'))['F']
    plans=json.load(open('alloc.json'))
    rules=['direct','packed','rebuild','hand','exact','cheap','predict','expert_split']
    data=defaultdict(lambda:[[0]*7 for _ in range(18)])
    base=[0]*18
    manual=[(sum(beams(x)),beams(x)[0]) for x in range(512)]
    lead=next(k for k,v in plans.items() if len(set(zip(v['s'],manual)))==len(set(v['s']))==4)
    counts=defaultdict(int)
    for x in range(512):
        old=sum(beams(x))
        assert old==main['y'][x]
        for e in range(18):
            z=step(x,e)
            base[e]+=2
            if z is None:continue
            base[e]+=2*(2 if e==12 else 1)+2*(e not in (13,17))
            new=sum(beams(z))
            def add(k,dispatch=0,probes=0,field=0,alu=0,writes=0,full=0,skip=0):
                a=data[k][e]
                for j,t in enumerate((dispatch,probes,field,alu,writes,full,skip)):a[j]+=t
            add('rebuild',field=4,alu=5,writes=1,full=1)
            for name in ('hand','exact','cheap'):
                if name=='hand':skip,cost=e>=15,0
                else:skip,cost=main[name][x][e],main[name+'_cost'][x][e]
                if skip:
                    assert new==old
                    add(name,1,cost,skip=1)
                else:add(name,1,cost,4,5,1,1)
            s=main['classes'][x]
            h=main['update'][s][e]
            assert main['decode'][h]==new
            add('predict',1,writes=int(h!=s))
            for name,q in plans.items():
                p=q['s'][x]
                node=q['roots'][p][e]
                depth=0
                while isinstance(node,list):
                    i,l,r=node
                    node=r if z>>i&1 else l
                    depth+=1
                assert node==q['s'][z] and q['decode'][node]==new
                add(name,1,depth,writes=int(p!=node),skip=int(not depth and p==node))
                counts[name]+=depth
    assert all(counts[k]==v['reads'] for k,v in plans.items())
    data['expert_split']=data[lead]
    print('expert split equivalent to',lead,'reads',counts[lead])
    print('lowest coordinate split',min((counts[k],k) for k,v in plans.items()
        if k!='base' and any(int(t.split('@')[1])<=10 for t in v['aliases'])))
    return main,plans,base,data

def run():
    m,p,base,d=batch()
    rows=[]
    for mix,extra in [('uniform',()),('contact',(12,13,14)),('quiet',(15,16,17))]:
        w=[1+7*(i in extra) for i in range(18)]
        N=512*sum(w)
        common=sum(a*b for a,b in zip(base,w))
        for R in (1,8):
            for demand in (1,0.125):
                options=[]
                for name in ['direct','packed',*d]:
                    if name in ('direct','packed'):
                        options.append(dict(name=name,mode='on-demand',bits=0,cold=0,
                             dispatch=0,probes=0,source=N*demand*(4 if name=='direct' else 1),
                             alu=N*demand*(5 if name=='direct' else 1),stores=0,
                             rebuild=N*demand,holds=0,decode=0))
                        continue
                    for mode,f in [('eager',1),('lazy',demand)]:
                        if mode=='lazy' and demand==1:continue
                        t=[sum(a*b for a,b in zip(column,w))*f for column in zip(*d[name])]
                        options.append(dict(name=name,mode=mode,bits=8 if name=='predict' else 2,
                                     cold=512*(R+2),dispatch=t[0],probes=t[1],source=t[2],
                                     alu=t[3],stores=t[4],rebuild=t[5],holds=t[6],decode=N*demand))
                for a in options:
                    cost=a['cold']+a['dispatch']+a['probes']*(1+R)+a['source']*R+a['alu']+a['stores']+a['decode']
                    a.update(mix=mix,R=R,demand=demand,N=N,shared=common,total=common+cost,
                             extra_per_edge=cost/N)
                rows.extend(options)
                best=lambda names:min((a['total'],a['name'],round(a['extra_per_edge'],4)) for a in options if a['name'] in names)
                print(mix,R,demand,'all',best([a['name'] for a in options]),'alloc',best(p),
                      'experts',best(['expert_split','hand','direct']),'base',best(['base']))
    with open('costs.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

if __name__=='__main__':run()
