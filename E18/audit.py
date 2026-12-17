"""Replay physical receipts independently. No generated weights or analysis code needed."""
from train import *
from check17 import optimize,legal,verifyrow,post,deepcopy
from lineage import unique
from arena18 import player18,fc
def verify(task,a,k,cpu,ev,book,X,start):
 j=0;i=start;ms=[];paid=0;counts=[]
 def get(kind):
    nonlocal j
    r=ev[j];j+=1
    assert r['seq']==j-1 and r['event']==kind and ('i' not in r or r['i']==i)
    assert j==1 or r['t']>=ev[j-2]['t']
    return r
 first=get('begin');e=get('ready')
 assert [first[z] for z in ['task','a','k','cpu']]==[task,a,k,cpu]
 assert e['teacher']['name']=='Stockfish 19' and e['settings']==[1,16] and e['start']==start
 for d,reserve in ([(300000,1500),(900000,3000)] if task=='long' else [(15000,650)] if task=='pilot' else [(15000,650),(30000,650),(60000,650)]):
    while ev[j]['event']=='inspect':
        h=get('inspect');assert h['cut']==d-reserve and h['t']<d-reserve+1
        v=get('screen');r=v['r']
        assert v['t']-h['t']+.001>=r['ms']>0
        verifyrow(r,book[i])
        if r['reason']=='ok':
            b=chess.Board(book[i]['fen'])
            def ask(n):
                nonlocal paid
                result=[]
                for u in r['moves']:
                    p=get('query');q=get('answer');w=q['value']
                    assert p['move']==q['move']==u and p['n']==q['n']==n
                    assert q['t']-p['t']+.001>=q['price']>=w['ms']>0
                    ms.append(q['t']-p['t']-q['price'])
                    assert w['d']>0 and w['n']>0
                    legal(w,b,u);result.append(w);paid+=1
                return result
            lo=[] if k=='Deep' else ask(12000)
            hi=[] if k=='Shallow' else ask(60000)
            entry=get('label');use,y=post(k,lo,hi)
            assert (entry['ok'],entry['y'])==(use,y)
            if use:X.append((r['B'],y))
        i+=1
    f=get('fit');end=get('saved')
    assert f['at']>=d-reserve and f['t']<=end['finish']<=d
    assert f['w']==optimize(X) and f['deadline']==d and f['n']==i and not f['exhaust'] and f['retained']==len(X)
    counts.append([d,i,len(X),paid,end['finish'],f['t']-f['at']])
 get('closed');assert j==len(ev)
 return i,dict(counts=counts,unpricedResidualMs=sum(ms),peak=max(ms),over5=sum(x>=5 for x in ms))
def catch(tag,fn,*args):
 try:fn(*args)
 except AssertionError:print('caught',tag,flush=True);return
 raise RuntimeError(tag)
def pathcheck(old,new):
 assert old['it']['pv']==new['it']['pv'] and old['x']==new['x']
def identity(p,sha0):
 assert sha(p)==sha0
def replay(a,k,idx,c,e):
 for t in idx:
    if t['event']!='screen' or t['r']['reason']!='ok':continue
    r=t['r'];new=collect.screen(c,dict(moves=r['path'],game=r['game']))
    assert new['moves']==r['moves'] and r['B']==new['B']
    for u,v in zip(r['old'],new['old']):pathcheck(u,v)
    q=idx[t['seq']+1];v=idx[t['seq']+2]['value']
    assert q['event']=='query'
    val=assess(e,board(r['path']),q['move'],q['n'])
    assert all(val[h]==v[h] for h in ('n','d','pv','cp','mate'))
    return r['game']
def mutations():
 catch('duplicate history',unique,{'x'},'x')
 catch('substitution',identity,player18('H'),sha(player17('aShallow')))
 for k,a,cpu in [('Shallow','a',2),('Stable','b',4)]:
    src=events('pilot',a,k);bk=book17(a)
    def bad(label,z):catch(label,verify,'pilot',a,k,cpu,z,bk,[],0)
    verify('pilot',a,k,cpu,src,bk,[],0)
    v=deepcopy(src);i=next(q['seq'] for q in v if q['event']=='label' and q['ok'])
    if k=='Stable':
        v[i-3]['value']['cp'],v[i-1]['value']['cp']=v[i-1]['value']['cp'],v[i-3]['value']['cp']
        v[i]['y']*=-1;bad('Stable reversed deep sign',v)
    else:
        v[i-1]['n']=v[i-2]['n']=60000;bad('deep behind cheap',v)
        w=deepcopy(src);w.insert(-2,w.pop(i));bad('label after fit',w)
        z=next(t['r'] for t in src if t['event']=='screen' and t['r']['reason']=='ok')
        # Same score, nonidentical line and nullspace feature perturbation.
        u=z['old'][0];p=deepcopy(u);p['it']['pv']=z['old'][1]['it']['pv'];p['x'][17]+=1
        assert dot(p['x'],prior)==dot(u['x'],prior)
        catch('equal score altered continuation',pathcheck,u,p)
def main(refresh):
 mutations();checks={};seen={};reports={}
 if refresh:
    pin(2)
    assert names14['H']==15
    for p in [player18('H'),Path(fc),Path(sf)]:identity(p,get('pins.json')[str(p.relative_to(base) if p.is_absolute() else p)])
 for row in schedule():
    for task,a,k,cpu in row:
        f=path18(task,a,k);ev=events(task,a,k);bk=book18(a)
        if task=='long':bk.extend(book18('x'+a))
        n,X=seen.get((a,k),(0,[]))
        end,checks[f]=verify(task,a,k,cpu,ev,bk,X,n)
        seen[a,k]=end,X
        if refresh:
            with ExitStack() as stack,teacher() as e:reports[f]=replay(a,k,ev,open17(stack,'H'),e)
        print(f,end,len(X),flush=True)
 write18('receipts.json',checks)
 if refresh:write18('refresh.json',reports)
if __name__=='__main__':main('live' in sys.argv)
