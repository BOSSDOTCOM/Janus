"""Prediction audit on roots and a balanced mixture of real static-evaluation events."""
import static20 as st
from evidence20 import *
from math import exp
P=st.PLAY
OBS=st.OBS
def prob(v):return 1/(1+exp(-v/200.))
def key(q):return q['a'],q['i']
def available(z,t=0):return [q for q in z if len(q['labels'])>t and q['labels'][t] is not None]
def common(z):
 pairs=groups(z,lambda q:(key(q),q['slot']))
 return [q for g in pairs.values() if {r['producer'] for r in g}==set(P) and len(g)==3 for q in g]
def field(z,t,role):
 cal=[[] for i in range(10)]
 mse=[];mae=[];flt=[];outcome=[];gap=[];absdif=[];severe=0;clamped=0
 for q in z:
    teacher=q['labels'][t];label=teacher['cp'];p=prob(label)
    for v in q['scores'].values():
        cp,y=v[role]
        if teacher['mate'] is None:
            mae.append(abs(cp-label))
            severe+=abs(cp-label)>=200
        pred=prob(cp)
        mse.append((pred-p)**2)
        flt.append((prob(y)-p)**2)
        absdif.append(abs(cp-y))
        clamped+=abs(cp)==26000
        if 'outcome' in q:outcome.append((pred-(q['outcome']+1)/2)**2)
        gap.append(pred-p)
        cal[min(9,int(pred*10))].append((pred,p))
 def measure(g):
    return [len(g),mean(u for u,v in g),mean(v for u,v in g)] if g else [0,None,None]
 y=list(map(measure,cal))
 return dict(n=len(mse),mse=mean(mse),floatMSE=mean(flt),mae=mean(mae) if mae else None,allMAEcount=len(mae),bias=mean(gap),qmae=mean(absdif),qmax=max(absdif),clamp=clamped,calibration=y,
      ece=sum(n*abs(a-b) for n,a,b in y if n)/len(mse),outcome=mean(outcome) if outcome else None,severeFraction=severe/len(mae) if mae else None)
def effects(z,t,who):
 d=[];f=[];o=[];signal=[]
 for q in z:
    p=prob(q['labels'][t]['cp'])
    a=[(prob(v['Neural'][0])-p)**2-(prob(v[who][0])-p)**2 for v in q['scores'].values()]
    for fit,v in q['scores'].items():
        neural=prob(v['Neural'][0]);base=prob(v[who][0])
        d.append((key(q),fit,(neural-p)**2-(base-p)**2))
        if 'outcome' in q:
            u=(q['outcome']+1)/2
            o.append((key(q),fit,(neural-u)**2-(base-u)**2))
        f.append((key(q),fit,(prob(v['Neural'][1])-p)**2-(prob(v[who][1])-p)**2))
    signal.append(mean(a))
 return dict(delta=uncertainty(d),float=uncertainty(f),outcome=uncertainty(o),wins=sum(x<0 for x in signal),losses=sum(x>0 for x in signal))
def block(rows,t=0,full=True):
 z=available(rows,t)
 if not z:return dict(n=0,total=len(rows))
 return dict(n=len(z),total=len(rows),roots=len({key(q) for q in z}),events=sum(q['count'] for q in z),
    black=sum(q['black'] for q in z),inCheck=sum(q['check'] for q in z),mates=sum(q['labels'][t]['mate'] is not None for q in z),
    teacherQuiet=sum(q['labels'][t]['quiet'] for q in z),arms={k:field(z,t,k) for k in OBS},
    contrasts={k:effects(z,t,k) for k in OBS if k!='Neural'} if full else None)
def detail(root,t):
 # Each position has equal mass for that role in the given stratum.
 out={'any':block(root,t)}
 for condition,fn in [
    ('quiet',lambda q:q['labels'][t]['quiet']),('checked',lambda q:q['check']),
    ('noisy',lambda q:q['labels'][t]['noisy']),('unbalanced',lambda q:abs(q['material'])>=300),
    ('balanced',lambda q:abs(q['material'])<100),('white',lambda q:not q['black']),('black',lambda q:q['black']),
    ('low',lambda q:q['size']<=16),('high',lambda q:q['size']>16)]:
    out[condition]=block([q for q in available(root,t) if fn(q)],t,False)
 return out
def diagnosis(z):
 roots=[q for q in z if q['producer']=='root']
 leaves=[q for q in z if q['producer'] in P]
 def table(t):
    result={}
    eligible=available(leaves,t);balanced=common(eligible)
    assert len(balanced)%3==0
    for group,joined in [('all',leaves),('common',balanced)]:
        result[group]=detail(joined,t)
        result[group]['producers']={k:block([q for q in joined if q['producer']==k],t) for k in P}
        result[group]['strata']={str(j):block([q for q in joined if q['slot']==j],t) for j in range(3)}
    result['own']={}
    for who in P:
        result['own'][who]=[field(u,t,who)['mse'] if u else None for u in ([q for q in balanced if q['producer']==who],[q for q in balanced if q['producer']!=who])]
    return result
 def effort(r):
    shared=available(available(r,0),1)
    if not shared:return dict(n=0)
    return dict(n=len(shared),low=block(shared,0),high=block(shared,1),changed=sum(q['labels'][0]['first']!=q['labels'][1]['first'] for q in shared),
        swing=dist(abs(q['labels'][0]['cp']-q['labels'][1]['cp']) for q in shared if not (q['labels'][0]['mate'] or q['labels'][1]['mate'])))
 return dict(roots=detail(roots,0),rootEffort=effort(roots),leaf=table(0),strongLeaf=table(1),leafEffort=effort(leaves))
def evaluate(dev=False):
 guard(dev);pin(0)
 allrows=st.unpack_union(dev)
 classifications=[q for q in allrows if q['producer']!='corner']
 result={}
 for a,q in sets(dev,classifications).items():
    r=result[a]=diagnosis(q)
    print(a,r['roots']['any']['n'],r['leaf']['common']['any']['n'],flush=True)
 publish('static.json',result,dev)
if __name__=='__main__':evaluate('trial' in sys.argv)