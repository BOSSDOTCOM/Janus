from algebra19 import *
def deep(c,r,d=4,w=prior):
 t=now();path=r['path'];old=[]
 for m in r['moves']:
    v=last(query(c,path,'depth %d searchmoves '%d+m))
    assert v['d']==d and v['pv'][0]==m
    b=board(path+v['pv'])
    ok=v['kind']=='cp' and abs(v['score'])<26000 and not (b.is_game_over() or b.is_repetition(3) or b.is_fifty_moves())
    x=facts(b,board(path).turn) if ok else None
    if x:assert dot(x,w)==v['score']
    old.append(dict(it=v,x=x,check=b.is_check(),clock=b.halfmove_clock,rep=b.is_repetition(2)))
 B=collect.difference([v['x'] for v in old]) if all(v['x'] for v in old) else None
 return dict(old=old,B=B,ms=1000*(now()-t))
def state(r):
 a,b=[board(r['path']+w['it']['pv']) for w in r['old']]
 return 'distinct' if a.board_fen()!=b.board_fen() else 'state' if a.epd()==b.epd() else 'placement'
def search(c,path,d,allowed=None):
 if allowed==[]:return None
 t=now();v=last(query(c,path,'depth %d'%d+(' searchmoves '+' '.join(allowed) if allowed else '')))
 assert v['d']==d and (not allowed or v['pv'][0] in allowed)
 return dict(v,elapsed=1000*(now()-t))
def cp(x):
 if x and x['kind']=='cp':return x['score']
def intervene(c,r,d,full=False):
 roots=deep(c,r,d);brief=[]
 for k,m in enumerate(r['moves']):
    p=r['path']+[m];orig=r['old'][k]['it']['pv'];z=roots['old'][k]['it']
    b=board(p);choices=sorted(u.uci() for u in b.legal_moves)
    if len(orig)<2 or len(z['pv'])<2 or b.is_game_over() or b.is_repetition(3) or b.is_fifty_moves():
        brief.append(None);continue
    a=orig[1];u=z['pv'][1]
    free=search(c,p,d-1);fixed=search(c,p,d-1,[a])
    rest=search(c,p,d-1,[v for v in choices if v!=a])
    new=search(c,p,d-1,[u])
    data=dict(free=free,fixed=fixed,rest=rest,new=new,played=u,original=a,n=len(choices))
    if all(cp(x)!=None for x in [z,free,fixed,new]+([rest] if rest else [])):
        assert -cp(z)==cp(free)==cp(new)==max(cp(fixed),cp(rest) if rest else -30000),data
        data['swing']=cp(free)-cp(fixed)
    if full:
        data['all']={v:search(c,p,d-1,[v]) for v in choices}
        if all(cp(x)!=None for x in [free,*data['all'].values()]):assert cp(free)==max(map(cp,data['all'].values()))
    if len(orig)>=3:
        v=search(c,p+[a],d-2);old=search(c,p+[a],d-2,[orig[2]])
        data.update(later=v,retain=old)
        if all(cp(x)!=None for x in [fixed,v,old]):assert -cp(fixed)==cp(v)>=cp(old)
        if d>=4 and not board(p+orig[1:3]).is_game_over():
            line=search(c,p+orig[1:3],d-3)
            data.update(merged=line)
            if cp(line)!=None and cp(old)!=None:assert -cp(line)==cp(old)
    brief.append(data)
 return dict(roots=roots,replies=brief,unrestricted=search(c,r['path'],d))
def independent(e,r,efforts):
 values=forced(e,board(r['path']),r['moves'],efforts)
 defense=[]
 for m,o in zip(r['moves'],r['old']):
    b=board(r['path']+[m])
    if len(o['it']['pv'])<2 or b.is_game_over():defense.append(None);continue
    choices={o['it']['pv'][1]}
    for a in values.values():
        pv=a['forced'][m]['pv']
        if len(pv)>1:choices.add(pv[1])
    defense.append(forced(e,b,choices,efforts))
 return dict(root=values,defense=defense)
def cases():
 pin(10)
 with ExitStack() as s,teacher() as e:
    c=client19(s,'H')
    for z in rd('extra.json'):
        if z['i'] not in (75,1119):continue
        r=collect.screen(c,dict(moves=z['path'],game=z['game']))
        assert zero(r['B']) and z['pv']==[v['it']['pv'] for v in r['old']]
        trials={str(d):intervene(c,r,d,True) for d in [3,4,5]}
        sf=independent(e,r,[180000,600000])
        controls=[]
        for m,o in zip(r['moves'],r['old']):
            p=r['path']+[m,o['it']['pv'][1]]
            controls.append(forced(e,board(p),[o['it']['pv'][2]],[180000,600000]))
        save19('case%d.json'%z['i'],dict(screen=r,trials=trials,analyst=sf,controls=controls))
        print(z['i'],[(d,[v['it']['score'] for v in t['roots']['old']]) for d,t in trials.items()],flush=True)
if __name__=='__main__':cases()
