from buy19 import *
from check17 import legal,verifyrow,post,deepcopy
from audit import catch,identity,pathcheck
def inspect_deep(r,q):
 x=[]
 for u,v in zip(r['moves'],q['old']):
    h=v['it'];assert h['d']==4 and h['pv'][0]==u
    b=board(r['path']+h['pv'])
    valid=h['kind']=='cp' and abs(h['score'])<26000 and not (b.is_game_over() or b.is_repetition(3) or b.is_fifty_moves())
    z=facts(b,board(r['path']).turn) if valid else None
    assert v['x']==z and (not z or dot(z,prior)==h['score'])
    x.append(z)
 assert q['B']==([a-b for a,b in zip(*x)] if all(x) else None)
def check(task,a,k,cpu,ev):
 book=book19(a);model=read19('policy.json')['model']
 challenger=k not in ['Fresh','Shallow']
 j=i=0;bank=0.;rng=random.Random(19121);cost=0;X=[];sweeps=[];ct=Counter();checks=[];over=0
 def pop(t):
    nonlocal j
    q=ev[j];j+=1
    assert q['seq']==j-1 and q['event']==t and q.get('i',i)==i
    if j>1:assert q['t']>=ev[j-2]['t']
    return q
 b=pop('begin')
 assert [b[z] for z in ['task','a','k','cpu']]==[task,a,k,cpu]
 if challenger:
    q=pop('policy');policy=read19('winner.json')['policy'] if k=='Revisit' else k
    assert q['name']==policy and q['limits']==dict(credit=26,reserve=42,pad=.15)
 h=pop('ready');assert h['teacher']['name']=='Stockfish 19' and h['settings']==[1,16]
 for d in ([0] if task=='fixed' else [20000] if task=='validation' else [15000,30000,60000]):
    while ev[j]['event']=='inspect':
        p=pop('inspect');assert p['cut']==d-650 and (not d or p['t']<d-649)
        rec=pop('screen');r=rec['r'];assert rec['t']-p['t']+.001>=r['ms']>0
        verifyrow(r,book[i]);ct['all']+=1
        if r['reason']=='ok':
            ct['eligible']+=1;B=r['B'];isnull=not any(B[1:17]);ct['zero']+=isnull
            ask=not isnull or k=='Shallow'
            if isnull and k=='Fresh':pop('omit')
            if isnull and challenger:
                v=pop('bank');t=v['start'];assert rec['t']<=t<=v['t']
                delta=bank+26-v['balance'];assert -.0001<=delta<=t
                # Bank cannot receive free positive credit between actions.
                bank=v['balance'];assert v['probe']==(bank>=42)
                if bank>=42:
                    ct['funded']+=1;x=None
                    if policy not in policies[:2]:
                        start=pop('runner');q=pop('facts');x=q['data']['x']
                        assert q['t']-start['t']>=q['data']['ms']>0 and len(x)==12
                        assert set(q['data'])=={'x','alts','edges','ms'}
                    u=rng.random() if policy=='Random' else None
                    act=pop('action');assert act['u']==u and act['act']==choose(policy,x,model,u)
                    if act['act']:
                        ct['renewed']+=1;item=pop('result')
                        assert item['t']-act['t']>=item['data']['ms']>0
                        inspect_deep(r,item['data']);B=item['data']['B'];ask=bool(B and any(B[1:17]))
                        if B:ct['static']+=1
            if ask:
                b=chess.Board(book[i]['fen']);lab=[]
                for m in r['moves']:
                    p=pop('query');q=pop('answer')
                    assert set(p)=={'event','seq','i','t','n','move'}
                    assert p['n']==q['n']==12000 and p['move']==m==q['move']
                    w=q['value'];assert q['t']-p['t']+.001>=q['price']>=w['ms']>0 and w['n']>0
                    legal(w,b,m);lab.append(w)
                ct['pairs']+=1;h=pop('label')
                retain,y=post('Shallow',lab,[])
                assert retain==h['ok'] and y==h['y']
                if isnull:
                    ct['zeroBought']+=1;ct['zeroUsed']+=int(retain)
                if retain:
                    X.append(dict(ok=True,B=B,target=y));ct['admit']+=1;ct['active']+=int(any(B[1:17]))
            if isnull and challenger:
                q=pop('debit')
                assert ev[j-2]['t']-t+.149<=q['debit']<=q['t']-t+.151
                bank-=q['debit'];assert abs(q['left']-bank)<1.e-6
                cost+=q['debit'];over=max(over,-bank)
        i+=1
    f=pop('fit');end=pop('saved')
    assert f['n']==i and f['retained']==len(X) and f['deadline']==d
    assert (not d and i==len(book)) or (d-650<=f['at']<=f['t']<=end['finish']<=end['t']<=d and i<len(book))
    if challenger:assert f['bank']<=bank+.0001
    trace=deletion(X,f['w']);sweeps.append(trace)
    checks.append(dict(d=d,count=dict(ct),saved=end['finish'],fit=f['t']-f['at'],balance=f['bank'],charged=cost,screen=ct['zero']*26-cost-f['bank'] if challenger else 0,peak=over))
 pop('closed');assert j==len(ev)
 return dict(check=checks,deletion=sweeps)
def clean(v):
 if isinstance(v,list):return [clean(u) for u in v]
 if isinstance(v,dict):return {k:clean(z) for k,z in v.items() if k!='ms'}
 return v
def fixed():
 out={}
 for i in range(12):
    a='p%02d'%i;u,v=[unpack('fixed',a,k) for k in arms[:2]]
    assert len(u[0])==len(v[0])==150 and u[1][-1]['w']==v[1][-1]['w']
    for l,r in zip(u[0],v[0]):
        assert clean(l['r'])==clean(r['r'])
        if 'B' in l and not any(l['B'][1:17]):assert not r['answers']
        else:assert clean(l)==clean(r)
    out[a]=[ledger19('fixed',a,k)[-2]['finish'] for k in arms[:2]]
 save19('fixed.json',out)
def audit(task):
 data={}
 for jobs in plan(task):
    for _,a,k,cpu in jobs:
        data[a+k]=check(task,a,k,cpu,ledger19(task,a,k))
    print(stamp(),task,len(data),flush=True)
 if task=='fixed':fixed()
 save19(task+'checks.json',data)
def replay():
 pin(2);out={}
 with ExitStack() as s,teacher() as e:
    c=client19(s,'H')
    for a in read19('selection.json')['fits']:
        for k in arms:
            rows=unpack('core',a,k)[0];v=[]
            for z in rows:
                if z['answers'] and not v or 'extra' in z:
                    r=z['r'];new=collect.screen(c,book19(a)[z['i']]);assert clean(r)==clean(new)
                    if 'extra' in z:assert clean(z['extra'])==clean(deep(c,r))
                    if not v:
                        lab=[assess(e,board(r['path']),m,12000) for m in r['moves']]
                        assert clean(lab)==clean(z['answers'])
                    v.append(z['i'])
            out[a+k]=v
        print('replayed',a,flush=True)
 save19('refresh.json',out)
if __name__=='__main__':
 for task in sys.argv[1:]:
    if task=='refresh':replay()
    else:audit(task)
