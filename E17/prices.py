"""Millisecond ledger and model geometry. Replay does not buy any lessons."""
from models import *
import re
def dimensions(X,w,k):
 r=radius+([2,3,2] if len(w)==21 else [])
 center=prior+[0]*(len(r)-18)
 ids=[i for i,b in enumerate(r) if b]
 cols=list(zip(*[x for x,y in X]))
 G=[[dot(cols[i],cols[j]) for j in ids] for i in ids]
 # Exact rational row reduction on controllable subspace
 M=[list(map(Fraction,t)) for t in G];rank=0
 for j in range(len(ids)):
    for h in range(rank,len(ids)):
        if M[h][j]:
            M[rank],M[h]=M[h],M[rank]
            for u in range(rank+1,len(ids)):
                f=M[u][j]/M[rank][j]
                M[u]=[x-f*y for x,y in zip(M[u],M[rank])]
            rank+=1;break
 diff=[dot(w,x)-y for x,y in X]
 return dict(n=len(X),rank=rank,p=len(ids),abs=st.mean(map(abs,diff)),rms=st.mean(v*v for v in diff)**.5,
  drift=sum(((w[i]-center[i])/r[i])**2 for i in ids)**.5,sat=[i for i in ids if abs(w[i]-center[i])==2*r[i]],
  clip=sum(abs(y)==125 for x,y in X),unique=len(set(tuple(x) for x,y in X)),zero=sum(not any(x[j] for j in ids) for x,y in X))
def devprices():
 w=load('results/bill.json')
 hist={k:w[k]['screen']+w[k]['labeled'] for k in ['policy','a','b','c','dev']}
 fit=float(re.search(r'seconds ([0-9.]+) stage',(root17/'learn17.log').read_text()).group(1))*1000
 return dict(raw=hist,tune=fit,main=hist['policy']+hist['a']+hist['dev']+fit,all=sum(hist.values())+fit)
def bill():
 p=devprices();res={};geom={};idx=read17('map.json')
 fees={m:t for m,_,h,t in read17('built/native.json')['items']}
 for a,label,X,w in allsets():geom[a+label]=dimensions(X,w,label)
 for task in ['time','work','match']:
    for a in 'abc':
        for k in arms[3:] if task=='match' else arms:
            ev=events(task,a,k)
            if task=='match':
                fit=ev[-2]
                res[a+'Match'+k]=dict(extra=fit['spent'],total=ev[-1]['t'],deep=sum(v['event']=='query' for v in ev)//2,keep=fit['retained'])
                continue
            samples0,fs=packed(task,a,k)
            for j,f in enumerate(fs):
                end=ev[f['seq']+1];v=ev[:f['seq']+1]
                assert end['event']=='saved'
                rows=samples0[:f['n']]
                tag=('Work' if task=='work' else '')+k+('' if j+1==len(fs) else str(j+1))
                key=a+tag
                paid={t['i'] for t in rows if t.get('ok')}
                screened=[t for t in rows if 'target' in t]
                calls=[x for x in v if x['event']=='answer']
                teacher=sum(x['price'] for x in calls)
                screen=sum(t['r']['ms'] for t in rows)
                policy=sum(x.get('policy_ms',0) for x in v)
                fit=sum(x['t']-x['at'] for x in v if x['event']=='fit')
                cost=end['finish'];residual=cost-teacher-screen-policy-fit
                assert residual>0
                fee=fees[idx[a][tag]]
                dev=p['main'] if k in ['Axiom','Margin','Conflict'] else 0
                res[key]=dict(n=len(rows),keep=len(paid),screened=len(screened),skip=Counter(t['r']['reason'] for t in rows if 'target' not in t),
                   deep=sum(bool(t['hi']) for t in screened),cheap=sum(bool(t['lo']) for t in screened),
                   mates=sum(mate(t['hi'] or t['lo']) for t in screened),small=sum(abs(gap(t['hi'] or t['lo']))<12 for t in screened),
                   clip=sum(abs(t['target'])==125 for t in screened if t['ok']),
                   spent=cost,unused=f['deadline']-cost,setup=ev[1]['t'],screen=screen,teacher=teacher,fit=fit,policy=policy,
                   disposal=ev[-1]['t']-cost if j+1==len(fs) else 0,other=residual,
                   calls=len(calls),nodes=sum(t['value']['n'] for t in calls),
                   thrown=sum(x['price'] for x in calls if x['i'] not in paid),
                   build=fee,first=cost+dev,amortized10=cost+dev/10,amortized100=cost+dev/100,deploy=cost+fee)
 out={}
 for tag in ['', 'Work']:
    for k in arms:
        out[tag+k]={key:st.mean(res[a+tag+k][key] for a in 'abc') for key in res['a'+tag+k] if key!='skip'}
 print('development',p)
 for k in arms:print(k,[round(out[k][f],2) for f in ('n','screened','deep','keep','spent')],round(out['Work'+k]['spent'],2))
 put('results/prices.json',dict(dev=p,rows=res,means=out,geometry=geom))
if __name__=='__main__':bill()
