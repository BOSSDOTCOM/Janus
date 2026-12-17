"""Search consequences of changing prices, with separate offline rule synthesis."""
from train15 import *
from contrasts import obs,loss,estimate,bymode,timechange,pos
from collections import Counter
def tests(task,idx):
 with ExitStack() as stack:
    c=clients(stack,['BT'])['BT']
    if task=='replay':
        for k in read('training/selection.json')['T'][idx::5]:
            p=sample0[k]['moves']
            f=f'research/{k:04}.json'
            if (here/f).exists():continue
            x=read(f'label/{k:04}.json')
            b=board(p)
            put(f,dict(free=query(c,p,'depth 3'),forced=[verifyline(c,b,p,m) for m in x['moves']]))
    else:
        cl={k:stack.enter_context(Client(here/'bin'/f'{k}.exe')) for k in read('weights.json') if k.endswith(('a','b'))}
        for i in range(idx,limit,5):
            p=sample0[i]['moves']
            f=f'refit/{task}/{i:03}.json'
            if (here/f).exists():continue
            # Additional labels separate from full-model evaluation
            b=board(p)
            r={k:query(v,p,'depth 3') for k,v in cl.items()}
            z=read(f'scan/{task}/{i:03}.json')
            missing=sorted({v['move'] for v in r.values()}-set(z['labels']['60000']['forced']))
            with teacher() as e:labs={m:assess(e,b,m,60000) for m in missing}
            put(f,dict(tests=r,extra=labs))
def case(x,old,new,forced,w):
 if 'moves' not in x:return dict(applicable=False)
 a,b=x['moves']
 margins=[last(v)['score'] for v in forced]
 it=[last(v)['pv'] for v in x['a']];updated=[last(v)['pv'] for v in forced]
 kind=all(last(v)['kind']=='cp' for v in forced)
 newgap=(margins[0]-margins[1]) if kind else None
 delta=[(t-u)*v for t,u,v in zip(w,prior,x['B'])]
 net=dot(w,x['B'])
 return dict(applicable=x['quiet'] and x['gap']<=150 and old==a,old=old,new=new,a=a,b=b,
    gap=x['gap'],pred=net,actual=newgap,forcedWin=kind and newgap<0,switched=new==b,
    third=new not in [a,b],reply=any(l[1:2]!=v[1:2] for l,v in zip(it,updated)),line=it!=updated,
    atoms=[-net,-dot(w,x['F']),-x['gap'],-sum(delta),-sum(map(abs,delta)),max(map(abs,delta)),
       -abs(dot(prior,x['F'])-x['gap']),sum(map(len,it)),int(it[0][1:2]==it[1][1:2]),sum(abs(q) for q in x['B'])])
def ranked(rows,formula):
 n=math.ceil(len(rows)/4)
 op,i,j=formula
 def value(r):
    x=r['atoms'];a,b=x[i],x[j]
    return {'single':a,'plus':a+b,'minus':a-b,'min':min(a,b),'max':max(a,b)}[op]
 return sorted(range(len(rows)),key=lambda k:-value(rows[k]))[:n]
def compare_rule(rows,rule):
 ok=[t for t in rows if t['applicable']]
 def result(k):
    a=[ok[i] for i in ranked(ok,k)]
    return dict(n=len(a),success=sum(t['switched'] for t in a))
 def count(q):
    return dict(n=len(q),move=sum(t['switched'] for t in q),forced=sum(t['forcedWin'] for t in q),reply=sum(t['reply'] for t in q),
          third=sum(t['third'] for t in q),undo=sum(t['reply'] and not t['forcedWin'] for t in q))
 return dict(n=len(rows),eligible=count(ok),forecast=count([t for t in ok if t['pred']<0]),hand=result(['single',0,0]),generated=result(rule))
def synthesis():
 w=read('weights.json')['BT'];train={}
 for k in read('training/selection.json')['T']:
    z=read(f'label/{k:04}.json');u=read(f'research/{k:04}.json')
    train[k]=case(z,z['free3']['move'],u['free']['move'],u['forced'],w)
 ok=[x for x in train.values() if x['applicable']]
 forms=[('single',i,i) for i in range(10)]+[(op,i,j) for op in ['plus','minus','min','max'] for i in range(10) for j in range(10) if i!=j]
 results=[sum(ok[i]['switched'] for i in ranked(ok,f)) for f in forms]
 best=forms[results.index(max(results))]
 put('training/axiom.json',dict(forms=forms,results=results,best=best,summary=compare_rule(list(train.values()),best),cases=train))
 print('program',best,compare_rule(list(train.values()),best))
def report(arm):
 rows=obs(arm)
 ms=['H','FR','FT','BR','BT','Flip']
 prog=read('training/axiom.json')['best']
 w=read('weights.json')['BT']
 cases=[case(r['pair'],pos(r,'H',3),pos(r,'BT',3),r['forced']['BT'],w) for r in rows]
 d=dict(n=len(rows),modes=bymode(rows,ms,['3','4','lo','hi','n','work']),clock={m:timechange(rows,m) for m in ms},cases=cases,axiom=compare_rule(cases,prog),effects={},halves={})
 for m,n in [('BT','FT'),('BT','H'),('FT','H'),('BT','BR'),('FT','FR'),('BR','FR'),('BR','H'),('FR','H'),('Flip','H')]:
    v=d['effects'][m+n]={}
    for k in ['3','4','lo','hi','n']:
        ks=[k,k+'2'] if k in ('lo','hi') else [k]
        x=[];hi=[];lo=[];wins=losses=same=0
        for r in rows:
            a,b=[st.mean(loss(r,pos(r,t,j)) for j in ks) for t in [m,n]]
            x.append(b-a)
            hi.append(b>=100 and a<25);lo.append(a>=100 and b<25)
            wins+=b-a>=25;losses+=a-b>=25;same+=pos(r,m,k)==pos(r,n,k)
        v[k]=dict(delta=estimate(x,2.498),secure=sum(hi),damage=sum(lo),better=wins,worse=losses,same=same)
 for split in 'ab':
    gap={m:[] for m in ['BR','BT','FR','FT']}
    for i,r in enumerate(rows):
        z=read(f'refit/{arm}/{i:03}.json')
        scores={**r['labels']['60000']['forced'],**z['extra']}
        for m in gap:
            x=scores[z['tests'][m+split]['move']]['cp']
            gap[m].append(min(300,max(t['cp'] for t in scores.values())-x))
    d['halves'][split]={m:estimate(gap[m]) for m in gap}
 eligible=[(x,r) for x,r in zip(cases,rows) if x['applicable']]
 d['unexpected']=sum(not x['applicable'] and loss(r,pos(r,'BT',3))-loss(r,pos(r,'H',3))>=25 for x,r in zip(cases,rows))
 d['transfer']={}
 for n in ['BT','FT','BR','FR']:
    z=[(x,r) for x,r in eligible if loss(r,x['a'])-loss(r,x['b'])>=25]
    d['transfer'][n]=dict(opportunities=len(z),correct=sum(pos(r,n,3)==x['b'] for x,r in z),improved=sum(loss(r,pos(r,n,3))<=loss(r,x['a'])-25 for x,r in z))
 put('results/'+arm+'.json',d)
 print(arm,d['axiom'],d['effects']['BTFT']['3'])
if __name__=='__main__':
 if sys.argv[1]=='lane':
    task=sys.argv[2];idx=int(sys.argv[-1]);pin(2+2*idx)
    sample0=sample('train' if task=='replay' else task)
    limit=int(sys.argv[3]);tests(task,idx)
 else:
    for a in sys.argv[1:]:
        if a=='synth':synthesis()
        elif a in ['l1','l2']:report(a)
        else:
            task,n=a.split(':')
            parallel([__file__,'lane',task,n])
