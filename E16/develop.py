from ask import *
def study(strict=False):
 start=time.perf_counter()
 data=data16('policy');w=partial('policy')
 replies={e['slot']:e['answers'] for e in load('actions/policyFull.json')['trace']}
 train=[r for r in data if r['slot']<700]
 val=[r for r in data if r['slot']>=700]
 prefix=''
 if strict:
    prefix='strict-'
    w=fit(train,steps=3)
    from make16 import build
    build('study',dict(study=w))
    file='study.json'
    if not (loc/file).exists():
        with ExitStack() as s:
            c=client('study',s)
            save(file,{str(r['slot']):[branch(c,r['path'],m,w) for m in r['moves']] for r in train})
    replies={int(k):v for k,v in load(file).items()}
 q=[];X=[];Y=[];C=[];R=[]
 for r in train:
    v=replies[r['slot']];x,j=primitive(r,w)
    X.append(x);Y.append(consequences(r,v,w));C.append(sum(t['ms'] for t in v))
    R.append(reveal(r,v[j],w,j))
 policy=dict(beta=ridge(X,Y),price=ridge(X,C),unit=st.mean(C)/2,scramble=R)
 # Learn once on development. Equal signal masks are a single test.
 def replay(rule,gate):
    spent=0;u=0;slots=[];buy=[];cap=sum(C)/4
    for _,key,j,r,x in schedule(train,w,rule,policy):
        if cap-spent<policy['unit']:break
        v=replies[r['slot']];spent+=v[j]['ms'];slots.append(r['slot'])
        if gate and not decide(gate,reveal(r,v[j],w,j)):continue
        if cap-spent<policy['unit']:break
        spent+=v[1-j]['ms'];u+=consequences(r,v,w);buy.append(r['slot'])
    return dict(gate=gate,u=u,spent=spent,slots=slots,buy=buy)
 gates=[[j,t,s] for j,values in [(1,[.5]),(2,[.5]),(3,[.5,2.5,6.5,14.5,29.5]),(4,[500,1500,3500])] for t in values for s in (-1,1)]
 plans=[replay('Axiom',g) for g in gates]
 best=min(plans,key=lambda p:(-p['u'],p['spent'],p['gate']))
 policy['gate']=best['gate']
 init=fit(train,steps=3)
 def evaluate(slots):
    chosen=set(slots)
    model=fit([fresh(r,replies[r['slot']]) if r['slot'] in chosen else r for r in train],initial=init,steps=7)
    residual=[min(250,abs(r['target']-dot(model,r['B']))) for r in val]
    return dict(w=model,mean=st.mean(residual),errors=residual)
 controls={}
 for k in ['Margin','Instability','Ridge','Uniform','Axiom','Frozen','Full']:
    p=best.copy() if k=='Axiom' else replay(k,None)
    if k in ['Frozen','Full']:p=dict(buy=[] if k=='Frozen' else [t['slot'] for t in train],spent=0 if k=='Frozen' else sum(C))
    v=evaluate(p['buy']);controls[k]=dict(**p,**v,criterion=v['mean']+.0001*p['spent'])
 policy['simple']=min(['Margin','Instability','Ridge'],key=lambda k:(controls[k]['criterion'],controls[k]['spent'],k))
 rng=random.Random(162);order=rng.sample(range(len(train)),len(train))
 chunk=len(order)//24
 swaps=[]
 for i in range(24):
    ids=order[i*chunk:(i+1)*chunk]
    slots=[train[t]['slot'] for t in ids]
    swaps.append(dict(ids=slots,cost=sum(C[t] for t in ids),expected=sum(dot(X[t],policy['beta']) for t in ids),**evaluate(slots)))
 save(prefix+'development.json',dict(plans=plans,controls=controls,swaps=swaps,training=len(train),validation=len(val),proxy=Y))
 save(prefix+'policy.json',policy)
 print('gate',policy['gate'],'simple',policy['simple'],'mean price',policy['unit'],'train seconds',time.perf_counter()-start)
 print([(k,v['mean'],len(v['buy'])) for k,v in controls.items()])
if __name__=='__main__':pin(2);study(len(sys.argv)>1)
