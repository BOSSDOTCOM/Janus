"""Intervene on the continuation, never on game outcomes. Exact endpoint rescoring and freshly reoptimized branches."""
from free20 import *
from suffix20 import Suffix
from formats import group as region
def rel(value,j):
 # A mate in the new job is measured from its own root.
 if abs(value)>=30000-52:value+=j if value<0 else -j
 return (-1 if j%2 else 1)*value
def endpoints(b,pv,view):
 q=evaluate_endpoint(b,pv,view)
 c=chess.Board(q['fen'])
 q['input']=hashlib.sha256(enc(list(rows(c,1)) + [int(c.turn)])).hexdigest()
 q['bins']=[region(c.king(t)^(0 if t else 56),4) for t in (True,False)]
 q['facts']=[(-1)**len(pv)*(x-y) for x,y in zip(*both(c,c.turn))]
 return q
def endpoint(b,pv,view,score,k):
 end=endpoints(b,pv,view)
 assert end['score'][k]==score,(k,b.fen(),pv,end,score)
 return end
def subline(p,tail,d,e):
 q=e.search(p+tail,d-len(tail))
 return dict(score=rel(q['score'],len(tail)),pv=tail+q['pv'],n=q['n'])
def recheck(b,p,d,view,e,k,m,old,branch):
 oldpv=old['it']['pv']
 assert len(oldpv)>=3 and oldpv[0]==m
 # No fresh board is allowed to forget the last moves or draw flags.
 replies={}
 after=b.copy();after.push_uci(m)
 for u in sorted(h.uci() for h in after.legal_moves):
    f=e.search(p+[m],d-1,only=u)
    replies[u]=[rel(f['score'],1),f['pv'],f['n']]
 v=branch['score']
 assert min(r[0] for r in replies.values())==v and replies[branch['pv'][1]][0]==v
 fixed3=subline(p,oldpv[:3],d,e)
 fixed2=subline(p,oldpv[:2],d,e)
 for q in (fixed2,fixed3):
    q['end']=endpoint(b,q['pv'],view,q['score'],k)
 assert fixed2['score']==replies[oldpv[1]][0] and fixed2['score']>=fixed3['score'] and fixed2['score']>=v
 return dict(at3=fixed3,at2=fixed2,replies=replies)
def route(a,i,view,S,F):
 src=roots(a)[i];p=src['path'];b=board(p)
 out=dict(a=a,i=i,initial=endpoints(b,[],view),depths={})
 if 'moves' in src:
    out['fixed']=[endpoints(b,old['it']['pv'],view) for old in src['old']]
    assert all(end['score']['H']==old['it']['score'] for end,old in zip(out['fixed'],src['old']))
    assert [x-y for x,y in zip(*(e['facts'] for e in out['fixed']))]==src['B']
 for d in depths(i,a,0):
    free={k:F['arms'][k][str(d)]['iters'][-1] for k in OBS}
    actions=sorted({u['pv'][0] for u in free.values()}|set(src.get('moves',[])))
    by={}
    for k,e in S.items():
        played=free[k]
        best=ascp(played)
        freeEnd=endpoint(b,played['pv'],view,best,k)
        branches={}
        for m in actions:
            q=e.search(p,d,only=m)
            end=endpoint(b,q['pv'],view,q['score'],k)
            branch=branches[m]=dict(score=q['score'],pv=q['pv'],n=q['n'],end=end)
            if m in src.get('moves',[]):
                old=src['old'][src['moves'].index(m)]
                branch.update(recheck(b,p,d,view,e,k,m,old,branch))
                if k=='H' and d==3:assert q['score']==old['it']['score']
        assert best==max(v['score'] for v in branches.values())==branches[played['pv'][0]]['score']
        by[k]=dict(selected=played['pv'][0],score=best,pv=played['pv'],end=freeEnd,moves=branches)
    out['depths'][str(d)]=by
 return out
def checkroute(a,i,r,deep=False,view=None):
 src=roots(a)[i]
 b=board(src['path'])
 assert a==r['a'] and i==r['i']
 assert set(r['depths'])==set(str(d) for d in depths(i,a,0))
 for d,by in r['depths'].items():
    assert set(by)==set(OBS)
    actions=set(src.get('moves',[]))|{v['selected'] for v in by.values()}
    for k,z in by.items():
        assert set(z['moves'])==actions and z['score']==z['end']['score'][k]==max(v['score'] for v in z['moves'].values())
        assert z['moves'][z['selected']]['score']==z['score']
        for m,u in z['moves'].items():
            assert u['pv'][0]==m and u['score']==u['end']['score'][k]
            if deep:
                assert view is not None and u['end']==endpoints(b,u['pv'],view)
            if m in src.get('moves',[]):
                r0=src['old'][src['moves'].index(m)]['it']['pv']
                for j in [2,3]:
                    z0=u['at'+str(j)]
                    assert z0['pv'][:j]==r0[:j] and z0['score']==z0['end']['score'][k]
                assert u['at2']['score']==u['replies'][r0[1]][0] and u['at2']['score']>=u['at3']['score']
                assert min(v[0] for v in u['replies'].values())==u['score']
                if deep:
                    c=b.copy();c.push_uci(m)
                    assert set(u['replies'])=={s.uci() for s in c.legal_moves}
                    for reply,(v,pv,n) in u['replies'].items():
                        assert pv[0]==reply and n>0
                        y=c.copy()
                        for move in pv:y.push_uci(move)
def name(a):return 'routes-'+a
def worker(j,offline=False):
 pin(2+2*j)
 with ExitStack() as s:
    view=View(DEMO)
    S={k:s.enter_context(Suffix(DEMO,k)) for k in OBS}
    for a in CROSS:
        q=allfree(a)
        for pos in range(10*j,len(q),50):
            part=f'{pos:04}'
            ix=list(range(pos,min(pos+10,len(q))))
            def askroute(i):return route(a,i,view,S,q[i])
            if offline:
                for i,row in zip(ix,blocks.readblock(name(a),part),strict=True):assert askroute(i)==row
            else:blocks.execute(name(a),part,ix,askroute,lambda i,v:checkroute(a,i,v))
            print(name(a),pos,utc(),flush=True)
def run():
 authorized()
 with cf.ProcessPoolExecutor(5) as pool:list(pool.map(worker,range(5)))
def trial():
 pin(0)
 fit='pilot0';view=View(fit);sample={}
 with ExitStack() as s:
    U={k:opener(s,fit,k) for k in OBS}
    S={k:s.enter_context(Suffix(fit,k)) for k in OBS}
    for i in range(2):
        F=getfree('exposed',i,U)
        v=route('exposed',i,view,S,F)
        checkroute('exposed',i,v,True,view)
        sample[str(i)]=v
        print('exposed',i,'pilot only',len(v['depths']),flush=True)
 put('verification/routes-dev.z',zlib.compress(enc(sample)))
if __name__=='__main__':globals()[sys.argv[1]]()
