"""Additional falsification tests after unmasking. No change of thresholds."""
from core import *
from selector import arms
from collect17 import events,packed
from check17 import pre
import re
def stress():
 clocks=read17('results/clocks.json');answers={}
 for k,parts in read17('entrants.json')['blocks'].items():
    v=read17('results/games.json')[k]
    lines=read17('results/ledger-'+k+'.json')
    flagged=set()
    for n in parts:
        block=read17('results/'+n+'.json')
        for message in block['messages']:
            assert re.search(r'Timeouts: [12]|Crashed: 0',message),message
        for file,i,j,error in clocks[n]['out']:
            p=Path(file);dc=read17((p.parent.parent/'run.json').as_posix())
            flagged.add(dc['order'][int(p.parent.name[1:])+i//2])
    pairs=[]
    for g,h in zip(lines[::2],lines[1::2]):
        assert g['index']==h['index'] and g['color']!=h['color']
        warn=any('time' in z['reason'] for z in [g,h])
        val=(g['win']+h['win'])/2
        pairs.append([g['block'],val,warn,g['index'] in flagged])
    assert len(pairs)==len(set(t['index'] for t in lines))
    means=[t[0] for t in v['fits']]
    def ci(ss,crit=2.498):
        u=st.mean(st.mean(t) for t in ss);d=crit*sum(st.variance(t)/len(t) for t in ss)**.5/len(ss)
        return [u,u-d,u+d]
    def sieve(predicate):return [[p for j,p,warn,m in pairs if j==s and predicate(warn,m)] for s in parts]
    unflag=sieve(lambda a,b:not a and not b)
    keep=sieve(lambda a,b:not b)
    worst=[[p if not warn else 0 for j,p,warn,m in pairs if j==s] for s in parts]
    crit=2.498 if k!='slow' else 1.96
    ph=st.mean(means);u=4.303*st.stdev(means)/math.sqrt(3)
    g=answers[k]=dict(outlierPairs=len(flagged),cleanN=sum(map(len,unflag)),removeClock=ci(keep,crit),dropBoth=ci(unflag,crit),pessimal=ci(worst,crit),
       omitFit=[st.mean(means[:i]+means[i+1:]) for i in range(3)],student=[ph,ph-u,ph+u])
    print(k,g)
 put('results/stress.json',answers)
def anatomy():
 book={k:book17(k) for k in 'abc'}
 p=read17('policy.json');summary={}
 for a in 'abc':
    t=packed('time',a,'Shallow')[0];u=packed('time',a,'Deep')[0]
    assert len(t)>len(u)
    ge=Counter()
    def distinct(rows):
        active=[r for r in rows if r.get('ok')]
        return [len(active),len(set(book[a][r['i']]['family'] for r in active)),len(set(tuple(r['r']['B']) for r in active))]
    for x,y in zip(t,u):
        r=x['r'];h=y['r']
        for key in ['reason','path','moves','select','B']:
            if key=='select':
                for i,j in zip(r.get(key,[]),h.get(key,[])):assert (i['pv'],i['n'],i['score'])==(j['pv'],j['n'],j['score'])
            else:assert r.get(key)==h.get(key)
        if x['lo']:
            ge['both']+=x['ok'] and y['ok']
            ge['deepOnly']+=y['ok'] and not x['ok']
            ge['cheapOnly']+=x['ok'] and not y['ok']
            ge['neither']+=not x['ok'] and not y['ok']
            ge['opposite']+=x['ok'] and y['ok'] and x['target']*y['target']<0
    # Replay the entire cheap stream with every future deep result unavailable.
    for k in arms[3:]:
        log=events('time',a,k)
        wants=[];bought=0
        for event in log:
            if event['event']=='screen':r=event['r'];lo=[]
            if event['event']=='answer' and event['n']==12000:lo.append(event['value'])
            if event['event']=='decision':
                assert pre(dict(r,lab=None,hi=object(),target=object(),price=object(),ok=object()),lo,k,p)==(event['want'],event['proof'])
                wants.append(int(event['want']))
            if event['event']=='answer' and event['n']==60000:bought+=1
        assert 2*sum(wants)==bought
    summary[a]=[distinct(t),distinct(u),distinct(t[:len(u)]),ge]
 print('support',summary)
 put('results/support.json',summary)
if __name__=='__main__':stress();anatomy()
