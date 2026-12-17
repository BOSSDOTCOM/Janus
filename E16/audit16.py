"""Falsification checks. Deliberately independent where possible, see Review."""
from student import *
import re
from copy import deepcopy
from certificate import independent
def consistent(q,w,z,r):
 assert q['it']['pv'][0]==r['moves'][z]
 b=board(r['path']);c=b.turn
 for u in q['it']['pv']:b.push_uci(u)
 if q['x'] is None:return
 # reverse the color order, sign, verify bishop and pawn statistics independently
 x=[v-u for u,v in zip(*both(b,not c))]
 assert x==q['x']
 assert [x[k] for k in (6,8,9)]==[a-h for a,h in zip(independent(b,c),independent(b,not c))]
 assert sum(v*t for v,t in zip(w,x))==q['it']['score']
def labels(row):
 assert all(v['pv'][0]==m for y in row['lab'] for m,v in zip(row['moves'],y))
 hi,lo=[u[1]['cp']-u[0]['cp'] for u in row['lab'][::-1]]
 assert row['target']==-max(-125,min(hi,125))
 assert row['ok']==(abs(hi)>=12 and lo*hi>0 and all(t['mate'] is None for z in row['lab'] for t in z))
def scan(a):
 pin(0);w=partial(a);count=0
 with ExitStack() as s:
    orig=client('H',s);mid=client('mid'+a,s)
    full={r['slot']:r['answers'] for r in action(a,'Full')['trace']}
    for r in rows16(a):
        i=r['slot'];b=board(r['path'])
        for row in [r]+([r['broad']] if r.get('broad',{}).get('reason')=='ok' else []):
            labels(row);count+=1
            direct=[];leaf=[]
            for j,(m,q) in enumerate(zip(row['moves'],row['old'])):
                consistent(q,prior,j,row)
                v=b.copy(stack=False);v.push_uci(m);direct.append(facts(v,b.turn));leaf.append(q['x'])
                if row is r and i in full:consistent(full[i][j],w,j,r)
                if row is r and i%10==0:
                    for c,record in [(orig,q)]+([(mid,full[i][j])] if i in full else []):
                        it=last(query(c,r['path'],'depth 3 searchmoves '+m))
                        assert all(it[t]==record['it'][t] for t in ['d','pv','kind','score','n'])
            for k,mat in [('F',direct),('B',leaf)]:assert row[k]==[a-b for a,b in zip(*mat)]
 print(a,'paired rows',count,flush=True)
def fault():
 tests=[]
 def catch(name,fn):
    try:fn()
    except (AssertionError,KeyError,ValueError):tests.append(name)
    else:raise AssertionError(name)
 a='a';r=data16(a)[0];w=partial(a)
 q=deepcopy(r);q['target']*=-1;catch('sign',lambda:labels(q))
 q=deepcopy(r);q['moves'].reverse();catch('candidate',lambda:labels(q))
 q=deepcopy(r['old'][0]);q['x'][12]+=1;catch('feature',lambda:consistent(q,prior,0,r))
 old=next(z for z in data16(a) if dot(w,z['old'][0]['x'])!=z['old'][0]['it']['score'])
 catch('stale',lambda:consistent(old['old'][0],w,0,old))
 from score import checkassignment
 catch('duplicate',lambda:checkassignment([{}]*4,[0,0]))
 def verify(m,p):
    assert sha(player(m))==sha(player(p))
 catch('binary',lambda:verify('aFrozen','aFull'))
 def ties(reverse,bad):
    rows=[dict(r,game='x'),dict(r,game='a')]
    if reverse:rows.reverse()
    out=rows if bad else [t[3] for t in schedule(rows,w,'Margin',policy)]
    assert out[0]['game']=='a'
 for rev in [True,False]:ties(rev,False)
 catch('unstable',lambda:ties(False,True))
 e=next(v for v in action(a,'Axiom')['trace'] if None in v['answers'])
 store={e['j']:e['answers'][e['j']]}
 catch('unpaid',lambda:store[1-e['j']])
 print('injections detected',tests)
def holdout(a):
 from examine import observations
 idx=load('map.json')
 for i,(r,t) in enumerate(zip(observations(a),book16(a))):
    assert r['game']==t['game']
    b=board(t['moves']);chosen=set(u['move'] for v in r['q'].values() for u in v.values())
    for k in r['labels'].values():
        for m,v in k['forced'].items():
            assert v['pv'][0]==m
            z=b.copy(stack=False)
            for u in v['pv']:z.push_uci(u)
        assert chosen<=set(k['forced']) and k['free']['pv'][0] in k['forced']
    for u in r['q'].values():
        for q in u.values():validate(b,q)
 if a=='val':return
 saved=load('results/'+a+'.json')
 for name,(t,c) in dict(parent=('Full','H'),update=('Full','Frozen'),adapt=('Axiom',simple)).items():
    y=[]
    for r in observations(a):
        scores={key:d['cp'] for key,d in r['labels']['60000']['forced'].items()}
        def score(m):return max(max(scores.values())-300,scores[r['q'][m]['20']['move']])
        y.append(sum(score(group[t])-score(group.get(c,c)) for group in idx.values())/3)
    u=sum(y)/len(y)
    h=2.394*(sum((v-u)**2 for v in y)/(len(y)*(len(y)-1)))**.5
    assert max(abs(v-w) for v,w in zip([u,u-h,u+h],saved['contrasts'][name]['20']['ci']))<1e-9
 print('independent 20 ms',a)
def gamecheck():
 for k,parts in load('entrants.json')['blocks'].items():
    records=load('results/ledger-'+k+'.json');z=load('results/games.json')[k]
    n=0;hist=[0]*5;wdl=[0]*3
    for name in parts:
        for file in sorted((loc/'games').glob(name+'-*/b*/games.pgn')):
            p=file.read_text();headers=re.findall(r'^\[White "(.*?)"\]\n\[Black "(.*?)"\]\n\[Result "(.*?)"\]',p,re.M)
            assert headers and len(headers)%2==0
            for j,(a,b,result) in enumerate(headers):
                pts={'0-1':0,'1/2-1/2':1,'1-0':2}[result]
                if a=='Control':pts=2-pts
                if j%2:hist[pts+first]+=1
                else:first=pts
                assert records[n]['win']==pts/2
                n+=1;wdl[2-pts]+=1
    assert n==len(records) and z['hist']==hist and z['wdl']==wdl
    n//=2
    p=sum(i*x for i,x in enumerate(hist))/(4*n)
    se=((sum(i*i*x for i,x in enumerate(hist))/16-n*p*p)/(n*(n-1)))**.5
    assert abs(z['score'][1]-(p-(1.96 if k=='slow' else 2.394)*se))<1e-10
    print('raw PGN independent',k,n,hist,p,se)
if __name__=='__main__':
 for k in sys.argv[1:]:
    if k=='train':
        for a in 'abc':scan(a)
    elif k=='fault':fault()
    elif k=='games':gamecheck()
    else:holdout(k)
