from panel19 import *
from remove19 import gram,minus,solve
import build15 as cc
def selected(t):
 if t['group'] not in ('panel','in'):return False
 def hit(k):return t[k][0]>0 and t[k][1]==t['best']
 return any(hit(k) and t[l][0]<=0 and t[l][1]!=t['best'] for k,l in [('Revisit','Delete'),('Delete','Revisit')])
def action(r,t):
 return dict(it=search(r,t['path'],3),clock=[query(r,t['path'],'movetime 20') for _ in range(5)])
def runextra():
 pin(2);models=read19('models.json')|dict(H=prior)
 cases=[z for z in read19('results/survival.json')['trials'] if selected(z)]
 cc.here=base/'out/p19/challenge';cc.out=cc.here/'scratch';out=[]
 with teacher() as e:
    for a,m in read19('map.json').items():
        training=unpack('core',a,'Revisit')[0]
        targets=[z for z in cases if z['a']==a]
        with ExitStack() as s:
            cs={k:client19(s,m[k]) for k in ['Revisit','Delete']}
            for t in targets:
                i=t['i'];r=training[i]['r'] if t['group']=='in' else read19('panel.json')[i]['r']
                trials={k:action(c,r) for k,c in cs.items()}
                if t['group']=='in':
                    X=[z for z in training if z.get('ok')];w=solve(minus(gram(X),training[i]))
                    assert w==collect.fit([z for z in X if z['i']!=i])
                    name=a+'one'+str(i);cc.emit(cc.out/name,w);h=cc.compile_one((name,False))
                    with Client(cc.here/'bin'/(name+'.exe')) as c:
                        c.query('startpos','depth 3')
                        trials['one']=action(c,r)|dict(w=w,digest=h,branch=deep(c,r,3,w))
                for k in ['Revisit','Delete']:assert trials[k]['it']['pv'][0]==t[k][1]
                moves=set(r['moves'])
                for q in trials.values():moves.update([q['it']['pv'][0]]+[v['move'] for v in q['clock']])
                y=forced(e,board(r['path']),moves,[600000])
                out.append(dict(t=t,r=r,trials=trials,teacher=y))
            v=[]
            for z in training:
                if z.get('ok') and 'extra' in z:v.append([z['i'],{k:deep(c,z['r'],4,models[m[k]]) for k,c in cs.items()}])
            save19('stress/'+a+'.json',v)
            print(a,len(out),len(v),flush=True)
 save19('extremes.json',out)
def check():
 models=read19('models.json')|dict(H=prior)
 v=Counter();h=Counter()
 for a,m in read19('map.json').items():
    data={z['i']:z for z in recovered(a)}
    for i,d in read19('stress/'+a+'.json'):
        z=data.pop(i);s=1 if z['target']>0 else -1
        static=[];live=[]
        for k,u in d.items():
            w=models[m[k]];static.append(s*dot(w,z['B']))
            assert k==['Revisit','Delete'][len(live)]
            vals=[cp(t['it']) for t in u['old']]
            if None in vals:live.append(None);continue
            live.append(s*(vals[0]-vals[1]))
            if u['B']:
                assert dot(w,u['B'])==vals[0]-vals[1]
                v[k+'collapse']+=zero(u['B'])
            v[k+'live']+=live[-1]>0;v[k+'static']+=static[-1]>0
        v['n']+=1
        for k,w in [('static',static),('live',live)]:
            if None in w:continue
            v[k+'gain']+=w[0]>0>=w[1];v[k+'harm']+=w[1]>0>=w[0]
            v[k+'increase']+=w[0]>w[1];v[k+'decrease']+=w[0]<w[1]
    assert not data
 for z in read19('extremes.json'):
    t=z['t'];table=z['teacher']['600000']['forced'];b=t['best']
    label='gain' if t['Revisit'][0]>0 else 'damage'
    r=z['trials'];s=table[b]['cp']-table[t['other']]['cp']
    print(t['group'],t['a'],t['i'],label,b,s,[(k,p['it']['pv'][0],sum(q['move']==b for q in p['clock'])) for k,p in r.items()])
    h[label]+=1;h[label+'persists']+=s>=12
    if 'one' in r:
        rows=unpack('core',t['a'],'Revisit')[0]
        u=r['one'];n=t['a']+'one'+str(t['i'])
        assert u['w']==collect.fit([q for q in rows if q.get('ok') and q['i']!=t['i']])
        cc.here=base/'out/p19/challenge';cc.out=cc.here/'scratch';cc.emit(cc.out/n,u['w'])
        assert cc.compile_one((n,False))==u['digest']
        with Client(cc.here/'bin'/(n+'.exe')) as c:
            assert search(c,z['r']['path'],3)['pv']==u['it']['pv']
 print(v,h);save19('results/boundary.json',dict(at4=v,subset=h))
if __name__=='__main__':
 if 'live' in sys.argv:runextra()
 check()
