"""Independent prospective replay, plus fail-closed fixtures. Use --at to stop before an answer."""
from models import *
from copy import deepcopy
def optimize(rows,reg=False):
 # Signed columns with last fixed coefficient 1. Exact integer enumeration including parity of step.
 w=prior+([0]*3 if len(rows[0][0])==21 else [])
 start=w[:];w.append(1)
 scale=radius+([2,3,2] if len(w)==22 else [])
 cols=list(zip(*[v+[-y] for v,y in rows]))
 gram=[[sum(i*j for i,j in zip(a,b)) for a in cols] for b in cols]
 for _ in range(10):
    for i,r in enumerate(scale):
        if r==0:continue
        c=start[i];cross=sum(v*z for j,(v,z) in enumerate(zip(w,gram[i])) if j!=i)
        def energy(x):
            fit=r*r*(x*x*gram[i][i]+2*x*cross);penalty=2025*(x-c)**2
            return (500*fit+len(rows)*penalty if reg else fit+penalty,(w[i]-x)%2)
        w[i]=min(range(c-2*r,c+2*r+1),key=energy)
 return w[:-1]
def checkfit():
 idx=read17('map.json');players=read17('models.json')
 n=0
 for a,k,X,w in allsets():
    assert optimize(X,k.startswith('Reg'))==w==players[idx[a][k]],(a,k)
    n+=1
 print('integer Gram proofs',n,flush=True)
def legal(q,b,u):
 assert q['pv'][0]==u
 t=b.copy(stack=False)
 for m in q['pv']:t.push_uci(m)
 return t
def verifyrow(r,t):
 assert r['game']==t['game'] and r['path']==t['moves'] and r['ms']>0
 b=chess.Board(t['fen'])
 if r['reason']!='ok':
    assert r['reason'] in ['check','mate','gap','material','nonstatic','nonquiet']
    return
 q,p=r['moves']
 assert q!=p and not b.is_check()
 for u in [q,p]:
    v=b.parse_uci(u)
    assert not b.is_capture(v) and not v.promotion
 assert 0<=r['gap']==r['select'][0]['score']-r['select'][1]['score']<=150
 vectors=[]
 for u,row,sel in zip([q,p],r['old'],r['select']):
    legal(sel,b,u)
    leaf=legal(row['it'],b,u)
    x=facts(leaf,b.turn);vectors.append(x)
    assert x==row['x'] and sum(i*j for i,j in zip(x,prior))==row['it']['score']==sel['score']
    assert row['it']['d']==sel['d']==3
 assert r['B']==[i-j for i,j in zip(*vectors)]
def pre(r,c,k,m):
 v=dict(B=r['B'],gap=r['gap'],game=r['game'])
 if k=='Deep':return True,None
 return action(k,v,c,m)
def post(k,low,d):
 v=d or low
 raw=v[0]['cp']-v[-1]['cp']
 signed=max(-125,min(raw,125))
 allow=abs(raw)>11 and all(z['mate']==None for z in v)
 if k=='Stable':allow=allow and (low[0]['cp']-low[1]['cp'])*raw>0 and all(z['mate']==None for z in low)
 return allow,signed
def ordered(ev):
 for j,e in enumerate(ev):
    assert j==e['seq'] and (not j or e['t']>=ev[j-1]['t'])
    if e['event']=='answer':
        q=ev[j-1]
        assert q['event']=='query' and all(e[x]==q[x] for x in ['move','i','n'])
        assert e['t']-q['t']+.001>=e['price']>=e['value']['ms']>0
        assert abs(e['t']-q['t']-e['price'])<5
def replay(task,a,k,ev,book,stop=-1):
 if stop<0:ordered(ev)
 m=read17('policy.json')
 assert ev[0]['event']=='begin' and ev[1]['teacher']['name']=='Stockfish 19' and ev[1]['settings']==[1,16]
 j=2;i=0;cnt=0
 def get0(event):
    nonlocal j
    z=ev[j];j+=1
    assert z['event']==event and ('i' not in z or z['i']==i)
    return z
 for d in stage_clock(task):
    while ev[j]['event']=='inspect':
        step=get0('inspect')
        assert step['cut']==d-650 and step['t']<d-650+.1
        z=get0('screen');r=z['r']
        assert z['t']-step['t']+.001>=r['ms']>0
        verifyrow(r,book[i])
        if r['reason']=='ok':
            def pay(n):
                result=[]
                for u in r['moves']:
                    h=get0('query');assert h['move']==u and h['n']==n
                    q=get0('answer')['value']
                    legal(q,chess.Board(book[i]['fen']),u)
                    assert q['d'] and q['n']>0
                    result.append(q)
                return result
            lo=[] if k=='Deep' else pay(12000)
            take,proof=pre(r,lo,k,m)
            issued=get0('decision')
            assert (take,proof)==(issued['want'],issued['proof'])
            if stop==i:return dict(cut=d,remaining=d-issued['t'],screen=r,bought=lo,decision=issued)
            hi=pay(60000) if take else []
            q=get0('label')
            assert post(k,lo,hi)==(q['ok'],q['y'])
            cnt+=q['ok']
        elif i==stop:return r
        i+=1
    fit=get0('fit');h=get0('saved')
    assert fit['n']==i and fit['deadline']==d and fit['retained']==cnt
    assert fit['t']<=h['finish']<=d and (fit['at']>=d-650 if task=='time' else i==180)
 get0('closed');assert j==len(ev)
 return i
def checkmatch(a,k,book):
 ev=events('match',a,k);ordered(ev)
 rows=[t for t in packed('work',a,'Shallow')[0] if t['lo']]
 p=read17('policy.json');x=lambda t:signals(t['r']['B'],t['lo'],t['r']['gap'],radius)
 rank0=sorted(rows,key=lambda t:(-rank(k,x(t),p,t['r']['game']),t['r']['game']))
 assert ev[1]['priority']==[t['i'] for t in rank0]
 payments=ev[2:-2]
 assert len(payments)%4==0 and ev[-2]['spent']<=3200 and ev[-1]['event']=='closed'
 for j in range(0,len(payments),4):
    i=rank0[j//4]['i']
    assert payments[j]['t']-ev[1]['start']<2971
    for answer,u in zip(payments[j+1:j+4:2],rank0[j//4]['r']['moves']):
        assert answer['i']==i and answer['n']==60000 and answer['move']==u
        legal(answer['value'],chess.Board(book[i]['fen']),u)
def auditlane(a):
 book=book17(a);n=0
 for k in arms:
    for task in ('work','time'):n+=replay(task,a,k,events(task,a,k),book)
    if k in arms[3:]:checkmatch(a,k,book)
 print('independent signed & clock audit',a,n,flush=True)
def challenge():
 k='Axiom';a='a'
 ev=events('work',a,k);s=book17(a)
 def reject(name,f):
    try:f()
    except (AssertionError,ValueError,KeyError):print('caught',name)
    else:raise RuntimeError(name)
 for label,field in [('free rejection','screen'),('ms as seconds','answer'),('stale leaf','branch'),('flipped teacher sign','label')]:
    t=deepcopy(ev)
    if field=='screen':
        r=next(y for y in t if y['event']=='screen' and y['r']['reason']!='ok')
        r['r']['ms']=0
    if field=='answer':next(y for y in t if y['event']=='answer')['price']/=1000
    if field=='branch':next(y for y in t if y['event']=='screen' and y['r']['reason']=='ok')['r']['old'][0]['it']['pv']=['a1a1']
    if field=='label':next(y for y in t if y['event']=='label' and y['ok'])['y']*=-1
    reject(label,lambda:replay('work',a,k,t,s))
 def ids(t):assert len({chess.Board(r['fen']).board_fen() for r in t})==len(t)
 reject('duplicate root',lambda:ids(s+[s[0]]))
 # Run identical cheap prefix against mutually incompatible payloads, and verify negative control fails.
 p=read17('policy.json')
 z=packed('work',a,k)[0]
 def shadow(chooser):
    for row in z:
        if not row['lo']:continue
        def test(bit):
            r=row['r']|dict(hi=[dict(cp=bit*900,mate=bit,pv=['zzzz'],ms=bit*1000)],retained=bit,ok=bit,target=-bit)
            return chooser(r,row['lo'])
        assert test(0)==test(1)
 shadow(lambda r,v:pre(r,v,k,p))
 reject('hidden label',lambda:shadow(lambda r,v:pre(r,v,k,p)[0]^bool(r['hi'][0]['cp'])))
 def pins(m):
    for h,_,x,t in read17('built/native.json')['items']:assert sha(player17(m[h]))==x
 m={h:h for h in read17('models.json')};pins(m)
 x,y=list(m)[:2];m[x],m[y]=y,x
 reject('swapped player',lambda:pins(m))
if __name__=='__main__':
 if len(sys.argv)==1:
    checkfit();parallel16([__file__,'lane'],3);challenge()
 elif sys.argv[1]=='lane':auditlane('abc'[int(sys.argv[2])])
 else:
    _,_,task,a,k,i=sys.argv
    print(json.dumps(replay(task,a,k,events(task,a,k),book17(a),int(i)),indent=1))
