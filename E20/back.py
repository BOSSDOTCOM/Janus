"""Development only. E19 Fresh selector and fit with new paid labels on identical pilot histories."""
import sys
sys.path.insert(0,'E19')
import buy19 as old
import collection as u
from util20 import *
import formats
def inputs():
 # Select the first admitted example, if any, from each of 1800 different games.
 labels=u.replay('pilot0')
 flags=(O/'pilot0.meta').read_bytes()
 j=0;data=[]
 for z in u.records('pilot0'):
    added=False
    for k in z['indices']:
        a,t=next(labels)
        if not added and flags[4*j]:
            data.append(dict(moves=z['moves'][:k],game=z['game'],absolute=a['cp'],row=j));added=True
        j+=1
    if len(data)==1800:return data
def collect():
 pin(0)
 cases=inputs()
 for i in range(0,len(cases),50):
    path=R/f'back/{i:04}.json'
    if path.exists():continue
    t=clock();out=[]
    with ExitStack() as s,old.teacher() as e:
        c=old.client19(s,'H')
        for z in cases[i:i+50]:
            r=old.collect.screen(c,z)
            q=dict(source=z,r=r,answers=[])
            if r['reason']=='ok' and not old.zero(r['B']):
                q['answers']=[old.assess(e,board(r['path']),m,12000) for m in r['moves']]
            out.append(q)
    put(path,dict(rows=out,seconds=clock()-t))
    print(utc(),i+50,flush=True)
def summary():
 cases=inputs()
 data=[];spent=0;reasons=Counter()
 for i in range(0,len(cases),50):
    q=obj(f'back/{i:04}.json');spent+=q['seconds'];data+=q['rows']
 assert cases==[v['source'] for v in data]
 rows=[];zeros=Counter();third=0
 for i,q in enumerate(data):
    r=q['r'];reasons[r['reason']]+=1
    if r['reason']!='ok':assert not q['answers'];continue
    if old.zero(r['B']):
        assert not q['answers'];a,b=[board(r['path']+v['it']['pv']) for v in r['old']]
        x=list(formats.rows(a,4))==list(formats.rows(b,4)) and a.turn==b.turn
        zeros['identical' if x else 'visible']+=1
        continue
    assert [v['pv'][0] for v in q['answers']]==r['moves']
    ok,y=old.target('Shallow',q['answers'],None)
    if not ok:continue
    rows.append(dict(i=i,B=r['B'],j=old.facts(board(r['path']),board(r['path']).turn),target=y,absolute=q['source']['absolute'],ok=True))
 fit=[v for v in rows if v['i']<1200]
 test=[v for v in rows if v['i']>=1200]
 fresh=old.collect.fit(fit)
 absolute=old.collect.fit([dict(v,B=v['j'],target=v['absolute']) for v in fit])
 def score(w):
    direct=[(old.dot(v['j'],w),v['absolute']) for v in test]
    p=[(old.dot(v['B'],w),v['target']) for v in test]
    return dict(weights=w,mae=stats.fmean(abs(u-v) for u,v in direct),pairabs=stats.fmean(abs(u-v) for u,v in p),correct=sum(u*v>0 for u,v in p),ties=sum(u==0 for u,v in p))
 result=dict(reasons=reasons,zeros=zeros,spent=spent,n=len(data),admitted=len(rows),fit=len(fit),test=len(test),Fresh=score(fresh),Absolute=score(absolute),H=score(old.prior))
 put('backward.json',result)
 print(result)
if __name__=='__main__':
 if 'live' in sys.argv:collect()
 summary()
