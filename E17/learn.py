"""Retrospective only. Training queries are exposed through a whitelisted projection."""
from core import *
from ask import ridge
from selector import *
def pool(k):
 rows=collect.allrows(k)
 return rows
def present(r):
 return dict(game=r['game'],B=r['B'],gap=r['gap'])
def tier(r):
 c,d=r['lab']
 # Fixed overhead from historical aggregate. Never charge a realized residual that reveals the other call.
 left,right=[sum(q['ms'] for q in z) for z in (c,d)]
 diff=.54
 return left+diff,right+diff
def example(r,v):
 ok,y=target('Shallow',v,None)
 return dict(ok=ok,target=y,B=r['B'])
def loss17(w,val):
 return st.mean(min(250,abs(dot(w,r['B'])-cap(gap(r['lab'][1])))) for r in val if r['reason']=='ok' and not mate(r['lab'][1]))
def train(rows):
 valid=[t for t in rows if t['reason']=='ok']
 X=[];Y=[];G=[];C=[]
 # 5-fold cross-fitted direction toward other games' deep solutions.
 for j in range(5):
    ref=collect.fit([example(t,t['lab'][1]) for i,t in enumerate(valid) if i%5!=j])
    for t in valid[j::5]:
        c,d=t['lab'];x=signals(t['B'],c,t['gap'],radius)
        X.append(x);Y.append(correction(c,d));C.append(tier(t)[1])
        # movement toward the cross-fitted student's prediction at an influential row
        proj=dot(ref,t['B'])
        def distance(v):return min(200,abs(proj-cap(gap(v))))
        G.append((distance(c)-distance(d))*min(x[13],2)/25)
 return dict(scale=radius,reliability=ridge(X,Y),gain=ridge(X,G),price=ridge(X,C),short=ridge([x[:10] for x in X],Y),rate=st.mean(Y),meanCost=st.mean(C),cut={})
def runplan(rows,k,m,limit=20000):
 bill=0;train=[];trace=[]
 for z in rows:
    if bill+200>limit:break
    bill+=z['ms']
    if z['reason']!='ok':
        trace.append([z['game'],False,bill]);continue
    r=present(z);c=None if k=='Deep' else z['lab'][0]
    # No access to the late answer or its runtime when deciding.
    want=k=='Deep' or action(k,r,c,m)[0]
    if k!='Deep':bill+=sum(q['ms'] for q in c)+.54
    d=None
    if want:d=z['lab'][1];bill+=sum(q['ms'] for q in d)+.54
    ok,y=target(k,c,d)
    train.append(dict(ok=ok,target=y,B=r['B']))
    trace.append([r['game'],want,bill,ok,y])
 return collect.fit(train),trace
def tune(model,rows,val):
 plans={};xset=[(signals(z['B'],z['lab'][0],z['gap'],radius),z['game']) for z in rows if z['reason']=='ok']
 for k in arms[3:]+['Ridge','NoPrice','NoValue','NoConflict']:
    values=sorted(rank(k,x,model,g) for x,g in xset)
    versions={}
    for frac in [.12,.25,.45]:
        cut=values[int(len(values)*(1-frac))]
        model['cut'][k]=cut
        costs=[]
        for j in range(3):
            rr=rows[:];random.Random(171+j).shuffle(rr)
            w,t=runplan(rr,k,model);costs.append([loss17(w,val),len(t),sum(row[1] for row in t),t[-1][2]])
        versions[frac]=[st.mean(u[0] for u in costs),cut,costs]
    opt=min(versions,key=lambda f:(versions[f][0],f)) if k!='Random' else .25
    model['cut'][k]=versions[opt][1];plans[k]=[opt,versions]
 return plans
def replay(rows,model,val):
 summary={}
 for k in arms+['Ridge','NoPrice','NoValue','NoConflict']:
    w,t=runplan(rows,k,model)
    summary[k]=dict(w=w,loss=loss17(w,val),trace=t)
 return summary
def stages(rows,val,m):
 # Five disjoint randomized episodes. Early & late checkpoints nested in episode.
 rng=random.Random(1768);rows=rng.sample(rows,len(rows))
 results=[]
 for i in range(5):
    block=rows[i*210:i*210+210]
    for length in [32,110]:
        bank=[z for z in block[:length] if z['reason']=='ok']
        init=[example(z,z['lab'][0]) for z in bank];w=collect.fit(init,steps=3)
        order=rng.sample(range(len(bank)),len(bank))
        forecast=[]
        for i0 in order[:15]:
            r=bank[i0];x=signals(r['B'],r['lab'][0],r['gap'],radius)
            forecast.append(evaluate(x,m))
        # Hold forecasts fixed before offering either action any more answers.
        def compare(deepen):
            cost=0;count=0;examples=init[:]
            for j in order if deepen else range(length,len(block)):
                if cost+165>1800:break
                if deepen:
                    z=bank[j];cost+=tier(z)[1];examples[j]=example(z,z['lab'][1])
                else:
                    z=block[j];cost+=z['ms']
                    if z['reason']!='ok':continue
                    cost+=tier(z)[0];examples.append(example(z,z['lab'][0]))
                count+=1
            refit=collect.fit(examples,initial=w,steps=7)
            return [loss17(refit,val),cost,count,refit]
        results.append(dict(episode=i,stage=length,w=w,x=[1,length/100,*[st.mean(v) for v in zip(*forecast)]],deep=compare(True),new=compare(False)))
 return results
def crossed(rows,val):
 V=[r for r in rows if r['reason']=='ok' and not any(map(mate,r['lab']))]
 out={}
 for which in (0,1):
    for rule in ['all','shallow','deep','stable']:
        t=[]
        for z in V:
            u,v=map(gap,z['lab'])
            ok={'all':True,'shallow':abs(u)>=12,'deep':abs(v)>=12,'stable':u*v>0 and abs(v)>=12}[rule]
            t.append(dict(B=z['B'],ok=ok,target=cap((u,v)[which])))
        w=collect.fit(t)
        out[str(which)+rule]=[sum(r['ok'] for r in t),loss17(w,val),w]
 return out
def main():
 t=now();p,a,b,c,dev=[pool(v) for v in ['policy','a','b','c','dev']]
 m=train(p)
 plans=tune(m,a,dev);print('rate',m['rate'],'fractions',{k:t[0] for k,t in plans.items()})
 put('policy.json',m);put('plans.json',plans)
 late=stages(b,dev,m)
 pred=ridge([r['x'] for r in late],[r['new'][0]-r['deep'][0] for r in late])
 test=stages(c,dev,m)
 for r in test:r['forecast']=dot(pred,r['x'])
 put('development.json',dict(fit=late,forecast=pred,transfer=test,held=replay(c,m,dev),cross=crossed(c,dev)))
 print('seconds',now()-t,'stage forecast',sum(r['forecast']*(r['new'][0]-r['deep'][0])>0 for r in test))
if __name__=='__main__':main()
