"""Supplementary historical refits. A new holdout for forecasting, no influence on sealed choices."""
from learn import *
def episodes(corpus,m):
 rng=random.Random(170416)
 rows=pool(corpus)
 rng.shuffle(rows)
 val=rows[900:]
 assert len(val)>=100
 out=[]
 # Six disjoint blocks. Heads 25 & 90. Two randomized orderings per stage, grouped by block.
 for g in range(6):
    stream=rows[g*150:g*150+150]
    for stage in [25,90]:
        bank=[]
        for r in stream[:stage]:
            if r['reason']=='ok':bank.append((present(r),r['lab'][0]))
        data=[example(r,c) for r,c in bank]
        w=collect.fit(data,steps=3)
        for repeat in range(2):
            order=rng.sample(range(len(bank)),len(bank))
            X=[evaluate(signals(bank[i][0]['B'],bank[i][1],bank[i][0]['gap'],radius),m) for i in order[:12]]
            z=dict(group=g,stage=stage,repeat=repeat,base=w,signals=[1,stage/90,*map(st.mean,zip(*X))],anchor=loss17(collect.fit(data,initial=w,steps=7),val))
            # Requests and debits separate from exposure. No peek at price or late answer for scheduling.
            ref={r['game']:r for r in stream[:stage]}
            for method in ['fresh','deepen']:
                ledger=[];ms=0;train=data.copy()
                for i in order if method=='deepen' else range(stage,len(stream)):
                    if ms>1200-180:break
                    if method=='deepen':
                        r=ref[bank[i][0]['game']];tierid=1
                    else:
                        r=stream[i];tierid=0
                        ledger.append(['screen',i,ms]);ms+=r['ms']
                        ledger.append([r['reason'],ms])
                        if r['reason']!='ok':continue
                    ledger.append(['buy',r['game'],tierid,ms])
                    price=.54+sum(q['ms'] for q in r['lab'][tierid]);ms+=price
                    y=example(present(r),r['lab'][tierid])
                    ledger.append(['answer',ms,y['ok'],y['target']])
                    if tierid:train[i]=y
                    else:train.append(y)
                assert ms<=1200
                new=collect.fit(train,initial=w,steps=7)
                z[method]=dict(w=new,ms=ms,loss=loss17(new,val),trace=ledger)
            z['gain']=z['fresh']['loss']-z['deepen']['loss']
            out.append(z)
 return dict(validation=[r['game'] for r in val],trials=out)
def replay17():
 m=read17('policy.json')
 train=episodes('b',m);u=train['trials']
 coef=ridge([t['signals'] for t in u],[t['gain'] for t in u])
 test=episodes('c',m)
 effects={}
 for t in test['trials']:t['forecast']=dot(coef,t['signals'])
 for stage in [25,90]:
    t=[y for y in test['trials'] if y['stage']==stage]
    group=[st.mean(y['gain'] for y in t if y['group']==j) for j in range(6)]
    mean=st.mean(group);s=2.571*st.stdev(group)/6**.5
    effects[stage]=dict(gain=[mean,mean-s,mean+s],correct=sum(y['gain']*y['forecast']>0 for y in t),positive=sum(y['gain']>0 for y in t),forecast=sum(y['forecast']>0 for y in t))
 d=read17('development.json')
 flip=sum((a['new'][0]-a['deep'][0])*(b['new'][0]-b['deep'][0])<0 for a,b in zip(d['transfer'][::2],d['transfer'][1::2]))
 print(effects,flip)
 put('results/swaps.json',dict(train=train,coef=coef,test=test,effects=effects,originalChanges=flip))
if __name__=='__main__':replay17()
