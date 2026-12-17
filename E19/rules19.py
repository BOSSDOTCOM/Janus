"""Pure student observation interface. No row identifiers, teachers or future data."""
from probe19 import *
from ask import ridge
from arena18 import open18
policies=['Uniform','Random','Near','Sensitive','Ridge','Axiom']
fields='bias distinct placement ncap checks ep lead horizon margin box canflip density'.split()
# Integer envelope of absolute E18 displacements. Includes every Shallow60 fit.
def envelope():
 names=rd('map.json');models=rd('models.json')
 return [max(abs(x-p) for x in xs) for p,xs in zip(prior,zip(*(models[m['Shallow60']] for m in names.values())))]
def observe(c,r,width):
 t=now();p=r['path'];side=board(p).turn
 vals=[];ncap=checks=0;alts=[];ep=0
 for m,o in zip(r['moves'],r['old']):
    b=board(p+[m]);a=o['it']['pv'][1];ep+=b.has_legal_en_passant()
    options=sorted(q.uci() for q in b.legal_moves if q.uci()!=a)
    ncap+=sum(b.is_capture(q) for q in b.legal_moves)
    checks+=sum(b.gives_check(q) for q in b.legal_moves)
    v=search(c,p+[m],2,options);alts.append(v)
    if cp(v)!=None:
        margin=-cp(v)-cp(o['it']);assert margin>=0
        dest=board(p+[m]+v['pv'])
        if not (dest.is_game_over() or dest.is_repetition(3) or dest.is_fifty_moves()):
            x=facts(dest,side)
            assert dot(prior,x)==-cp(v)
            bound=sum(q*abs(i-j) for q,i,j in zip(width,x,o['x']))
            vals.append((margin,bound))
 gap0=min([u for u,v in vals],default=500)
 rel=min([(u+1)/(1+v) for u,v in vals],default=99)
 k=state(r)
 x=[1,int(k=='distinct'),int(k=='placement'),min(1,ncap/8),min(1,checks/4),int(ep>0),int(r['old'][0]['it']['pv'][1]!=r['old'][1]['it']['pv'][1]),sum(len(u['it']['pv']) for u in r['old'])/8,min(1,gap0/50),min(1,max((v for u,v in vals),default=0)/100),int(rel<=1),min(2,rel)]
 return dict(x=x,alts=alts,edges=vals,ms=(now()-t)*1000)
def key(x,lits):return all((x[j]<=v)==k for j,v,k in lits)
def decide(k,x,model):
 assert len(x)==len(fields)
 if k=='Axiom':return key(x,model['rule'])
 if k=='Near':return x[8]<=.20
 if k=='Sensitive':return bool(x[10])
 if k=='Ridge':return dot(x,model['ridge'])>=model['cut']
 raise ValueError(k)
def choose(k,x,model,u):
 if k=='Random':return u<.5
 return k=='Uniform' or decide(k,x,model)
def dev(j):
 pin(2*j+2)
 t=now();rows=[];width=envelope();paid=0
 with ExitStack() as s,teacher() as e:
    c=client19(s,'H')
    pert=[open18(s,rd('map.json')[a]['Shallow60']) for a in ['f00','f08','f15']]
    for i,z in enumerate(book19('dev')):
        if i%4!=j:continue
        r=collect.screen(c,z);item=dict(i=i,r=r);rows.append(item)
        if r['reason']!='ok' or not zero(r['B']):continue
        v=observe(c,r,width);d=deep(c,r)
        flipped=[]
        for p in pert:
            flipped.append([search(p,r['path']+[m],2) for m in r['moves']])
        item.update(observe=v,d=d,pert=flipped)
        if d['B'] and not zero(d['B']):
            b=board(r['path']);item['lab']=[assess(e,b,m,12000) for m in r['moves']];paid+=2
 save19('learn/%d.json'%j,dict(rows=rows,ms=1000*(now()-t),paid=paid))
 print(j,len(rows),paid,now()-t,flush=True)
def learn():
 import itertools
 t=now();a=sorted([z for j in range(4) for z in read19('learn/%d.json'%j)['rows'] if 'observe' in z],key=lambda r:r['i'])
 X=[z['observe']['x'] for z in a]
 Y=[int('lab'in z and target('Shallow',z['lab'],None)[0]) for z in a]
 P=[z['d']['ms']+sum(q['ms'] for q in z.get('lab',[])) for z in a]
 bill=sum(z['observe']['ms'] for z in a)
 literals=[]
 for j in range(1,len(fields)):
    for v in sorted({x[j] for x in X})[:-1]:
        if 0.15*len(a)<=sum(x[j]<=v for x in X)<=.85*len(a):
            literals.extend([(j,v,b) for b in [False,True]])
 # enumerate conjunctions, price actual queries. Prefer shorter equivalent rule.
 best=-1;tried=0;distinct=set();leader=None
 for n in range(3):
    for rule in itertools.combinations(literals,n):
        if n==2 and rule[0][0]==rule[1][0]:continue
        tried+=1
        z=tuple(i for i,x in enumerate(X) if key(x,rule))
        if z in distinct or len(z)<.25*len(a):continue
        distinct.add(z)
        value=sum(Y[i] for i in z)/(bill+sum(P[i] for i in z))
        if value>best:best=value;leader=rule
 w=ridge(X,Y)
 model=dict(fields=fields,width=envelope(),rule=leader,ridge=w,cut=stats.median(dot(w,x) for x in X),tried=tried,distinct=len(distinct),efficiency=best)
 summary={}
 for k in policies:
    changed=[];admit=[];flip=[];cost=bill if k not in policies[:2] else 0
    gen=random.Random(69)
    for i,z in enumerate(a):
        if not choose(k,X[i],model,gen.random()):continue
        cost+=P[i];admit.append(Y[i]);o=[v['it']['pv'][1] for v in z['r']['old']]
        changed.append(int(o!=[v['it']['pv'][1] for v in z['d']['old']]))
        flip.extend(int(o!=[v['pv'][0] for v in q]) for q in z['pert'])
    summary[k]=[len(admit),sum(admit),sum(changed),sum(flip),len(flip),cost]
 print(model,summary,now()-t,flush=True);save19('policy.json',dict(model=model,summary=summary))
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='lane':dev(int(sys.argv[2]))
 else:
    if 'replay' not in sys.argv:parallel16([__file__,'lane'],4)
    learn()
