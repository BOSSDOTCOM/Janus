"""Decision decomposition. A scalar gap can vanish for several distinct reasons."""
from evidence20 import *
import routes20 as rt
import short20 as sh
def rootsets(z):
 head=z['tree'][0]
 diff={}
 for a,k in enumerate(sh.OBS):
    for b,h in enumerate(sh.OBS):
        if a==b:continue
        A=z['solver'][k];B=z['solver'][h]
        optA=set(head['opt'][a]);optB=set(head['opt'][b])
        # Follow the other's PV, then allow every reply to its initial move to change.
        first=A['pv'][0];branch=B['forced'][first]
        frozen=A['follow'][b];free=branch[0]
        assert free<=B['value']
        changed=next((j for j,(u,v) in enumerate(zip(A['pv'],B['pv'])) if u!=v),len(A['pv']) if A['pv']==B['pv'] else min(len(A['pv']),len(B['pv'])))
        different=A['pv']!=B['pv']
        lossCert=next((i for i,(u,j,row) in enumerate(A['route']) if u not in z['tree'][A['route'][i-1][1] if i else 0]['opt'][b]),None)
        if lossCert is None and '.' not in z['tree'][A['route'][-1][1]]['opt'][b]:lossCert=len(A['pv'])
        diff[k+'/'+h]=dict(disjoint=not optA.intersection(optB),tied=len(optB)>1,first=first,changed=first!=B['pv'][0],
            pvDivergence=changed if different else None,firstSuboptimal=lossCert,rescore=frozen,reoptimized=free,value=B['value'],
            regret=B['value']-free,frozenError=frozen-free,states=[A['pv'],B['pv']])
 return dict(a=z['a'],i=z['i'],nodes=len(z['tree']),counts=z['counts'],compare=diff,optimal=dict(zip(z['names'],head['opt'],strict=True)))
def gap(z):return z[0]-z[1]
def sign(t):return (t>0)-(t<0)
def directions(x,y):return 'reverse' if x*y<0 else 'from tie' if y and not x else 'to tie' if x and not y else 'held'
def switch(rec,d,src,k):
 m=src['moves']
 base=[x['score'][k] for x in rec['fixed']]
 alt=rec['depths'][str(d)][k]
 br=[alt['moves'][u] for u in m]
 fixed3=[z['at3']['score'] for z in br]
 fixed2=[z['at2']['score'] for z in br]
 reopt=[z['score'] for z in br]
 replies=[z['pv'][1] for z in br]
 pairs=[v['it']['pv'] for v in src['old']]
 replyChange=[p!=pv[1] for p,pv in zip(replies,pairs)]
 choiceChange=[z['at2']['pv'][2:3]!=pv[2:3] for z,pv in zip(br,pairs)]
 v=[gap(y) for y in [base,fixed3,fixed2,reopt]]
 assert all(old>=now for old,now in zip(fixed2,reopt))
 assert all(old<=now for old,now in zip(fixed3,fixed2))
 assert sum(v[j]-v[j-1] for j in range(1,4))==v[-1]-v[0]
 return dict(old=v[0],after3=v[1],after2=v[2],after1=v[3],
    gapChanges=[v[j]-v[j-1] for j in range(1,4)],order=directions(v[0],v[3]),
    replyChange=any(replyChange),choiceChange=any(choiceChange),sameNewReply=any(replyChange) and replies[0]==replies[1],
    replyStrict=fixed2!=reopt,moverStrict=fixed3!=fixed2,
    tie=v[3]==0,third=alt['selected'] not in m,thirdStrict=alt['score']>max(reopt),
    outsideMargin=alt['score']-max(reopt),material=gap([q['facts'][0] for q in rec['fixed']]),
    same=rec['fixed'][0]['input']==rec['fixed'][1]['input'],
    samePlacement=rec['fixed'][0]['fen'].split()[0]==rec['fixed'][1]['fen'].split()[0],
    kings=[q['bins'] for q in rec['fixed']])
def relate(q,src,tag):
 d=q['depths'][tag];pairs={}
 for a in rt.OBS:
    x=d[a]
    for b in rt.OBS:
        if a==b:continue
        y=d[b]
        one=y['moves'][x['selected']]
        # The best score over the entire root is independent of the nominated subset.
        v=one['score'];val=y['score'];stand=x['end']['score'][b]
        assert v<=val
        pairs[a+'/'+b]=dict(solved=val,choice=x['selected'],other=y['selected'],changed=x['selected']!=y['selected'],
           optimum=v==val,fixedPV=stand,resolved=v,loss=val-v,frozenError=stand-v,
           ranking=directions(stand-val,v-val),falsePreferred=stand>val>v,
           tieLineChanged=stand==val and v<val,sampledOptimal=sum(r['score']==val for r in y['moves'].values()))
 return dict(a=q['a'],i=q['i'],d=int(tag),pairs=pairs,kind=src.get('kind'),switch={k:switch(q,int(tag),src,k) for k in rt.OBS} if 'moves' in src else None)
def policy(z):
 out={}
 for k in rt.OBS:
    cases=[v['switch'][k] for v in z]
    out[k]=dict(n=len(cases),ties={name:sum(not u[name] for u in cases) for name in ['old','after3','after2','after1']},
                order=Counter(v['order'] for v in cases),changed=[sum(v['gapChanges'][j]!=0 for v in cases) for j in range(3)],
                strictSteps=[sum(v['gapChanges'][j]!=0 and v['after1']!=0 for v in cases) for j in range(3)],
                fields={name:sum(v[name] for v in cases) for name in ('replyChange','choiceChange','sameNewReply','replyStrict','moverStrict','third','thirdStrict','same','samePlacement')},
                zeroSeparations=[sum(v['old']==0 and v[tag]!=0 for v in cases) for tag in ('after3','after2','after1')])
 return out
def summary(rows):
 if not rows:return dict(n=0)
 out=dict(n=len(rows),pairs={})
 for k in rows[0]['pairs']:
    d=out['pairs'][k]={};q=[v['pairs'][k] for v in rows]
    d['n']=len(q);d['changed']=sum(t['changed'] for t in q);d['optimum']=sum(t['optimum'] for t in q)
    d['frozenMisleads']=sum(t['falsePreferred'] for t in q)
    d['ranking']=Counter(t['ranking'] for t in q)
    d['loss300']=mean(min(300,t['loss']) for t in q)
    d['frozenError']=dist(t['frozenError'] for t in q)
    d['differs']=sum(t['frozenError']!=0 for t in q)
    d['high']=sorted([(abs(t['frozenError']),v['a'],v['i']) for t,v in zip(q,rows)],reverse=True)[:3]
 if rows[0]['switch']:
    out['categories']={str(k):policy(v) for k,v in groups(rows,lambda t:t['kind']).items()}
    out['switch']=policy(rows)
 return out
def rows(dev):
 if dev:
    example=json.loads(zlib.decompress((R/'verification/routes-dev.z').read_bytes()))
    for q in example.values():
        src=rt.roots('exposed')[q['i']]
        for tag in q['depths']:yield relate(q,src,tag)
 else:
    for a in rt.CROSS:
        for q in rt.blocks.read(rt.name(a)):
            src=rt.roots(a)[q['i']]
            for tag in q['depths']:yield relate(q,src,tag)
def evaluate(dev=False):
 pin(0);guard(dev)
 result=[rootsets(t) for a in (['choice'] if dev else sh.SHORT) for t in sh.blocks.read(sh.name(a))]
 raw=list(rows(dev))
 counts={}
 for name,rs in ({'exposed':raw} if dev else sets(dev,raw)).items():
    counts[name]={str(d):summary([q for q in rs if q['d']==d]) for d in [3,4,5]}
 publish('minimax.json',result,dev)
 publish('paired-lines.z',raw,dev)
 publish('routes.json',counts,dev)
 print('PASS',len(result),sum(z['nodes'] for z in result),'retained small nodes',len(raw),'releases')
if __name__=='__main__':evaluate('trial' in sys.argv)
