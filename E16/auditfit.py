from student import *
from copy import deepcopy
from collections import Counter
def solve(X,init=prior,sweeps=10):
 # Columns signed opposite implementation, integer Gram matrix with exact penalty
 col=list(zip(*[[-x for x in f]+[y] for f,y in X]))
 g=[[sum(a*b for a,b in zip(u,v)) for v in col] for u in col]
 w=init[:]+[1]
 for s in range(sweeps):
    for i in range(1,17):
        c=prior[i];b=radius[i]
        cross=sum(a*x for a,x in zip(g[i],w))-g[i][i]*w[i]
        w[i]=min(range(c-2*b,c+2*b+1),key=lambda t:((g[i][i]*t*t+2*t*cross)*b*b+2025*(t-c)**2,(w[i]-t)%2))
 return w[:-1]
def check(a):
 raw=rows16(a);r=raw[:1000]
 eligible=[q for q in r if q['ok']]
 pairs=lambda rs,k='B':[(v[k],v['target']) for v in rs if v['ok']]
 w=solve(pairs(r),sweeps=3)
 assert w==partial(a)
 train=load('training/'+a+'.json');results=train['results']
 assert solve(pairs(raw[:1000+train['more']]))==results['More']['w']
 assert 0<=train['more']==min(40,int(1000*train['savings']/sum(train['bill'][1:])))
 assert solve(pairs(r))==results['Frozen']['w']
 both=[v for v in r[:250] if v['ok'] and v['broad'].get('ok')]
 for k in ['B','F']:
    assert solve(pairs(both,k))==results['Q'+k]['w']
    assert solve(pairs([v['broad'] for v in both],k))==results['B'+k]['w']
 reference=action(a,'Full')['trace']
 ref={m['slot']:m['answers'] for m in reference}
 for key in rules+['Full','Sham']:
    z=action(a,key);events=z['trace']
    chosen={v['slot']:v for v in events}
    assert len(chosen)==len(events)
    X=[]
    for q in eligible:
        i=q['slot'];x=q['B'];answers=chosen.get(i,{}).get('answers',[None,None])
        for l,h in zip(answers,q['old'] if key=='Sham' else ref[i]):
            if l:
                assert l['x']==h['x']
                for tag in ['d','pv','n','score','kind']:assert l['it'][tag]==h['it'][tag]
        if all(t and t['x'] for t in answers):
            u,v=answers
            x=[h-l for h,l in zip(u['x'],v['x'])]
        X.append((x,q['target']))
    assert solve(X,w,7)==results[key]['w'],(a,key)
    total=z['overhead']+sum(t['ms'] for v in events for t in v['answers'] if t)
    assert abs(total-z['spent'])<1e-5
    if key not in rules:continue
    assert abs(z['cap']-len(eligible)*2*policy['unit']*dict(Low=.1,High=.5).get(key,.25))<1e-6
    unit=policy['unit'];last_event=events[-1]
    assert total>=z['cap']-unit-.1 or len(events)==len(eligible)
    t=0
    for e in events:
        assert t<=z['cap']-unit+.0001
        one=e['answers'][e['j']]
        if e['answers'][1-e['j']]:assert t+one['ms']<=z['cap']-unit+.0001
        t=e['elapsed']
    # Only answer store in scope is a dictionary of physically purchased individual branches
    allowed={(v['slot'],j):h for v in events for j,h in enumerate(v['answers']) if h}
    def acquire(row,j):return allowed.pop((row['slot'],j))
    repeat=spend(eligible,w,key,policy,acquire,z['cap'],events)
    assert not allowed
    assert [{k:x for k,x in e.items() if k!='elapsed'} for e in events]==[{k:x for k,x in e.items() if k!='elapsed'} for e in repeat['trace']]
 print(a,'integer coefficients and masked logs',len(results),flush=True)
if __name__=='__main__':
 pin(0)
 for a in 'abc':check(a)
