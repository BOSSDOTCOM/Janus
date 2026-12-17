"""Exploratory outcome-conditioned case studies. Independent legal continuation."""
from probe import *
from contest import loadset
def continue14(c,p,u):
 b=board(p+[u]);line=[]
 for _ in range(220):
    if b.is_game_over(claim_draw=True):break
    r=c.query(pos(p+[u]+line),'nodes 8000')
    b.push_uci(r['move']);line.append(r['move'])
 return dict(line=line,result=b.result(claim_draw=True))
def study(e,cl,p,other,meta):
 tests=readings(cl,p,['C','D','H','K','A'])
 z=assess(e,p,tests,other)
 z.update(meta=meta,force={},continuations={})
 for u in other:
    z['force'][u]={}
    for m in ['C','D']:
        c=cl[m];c.set(Diagnostics='false')
        z['force'][u][m]=query(c,p,'depth 5 searchmoves '+u)
        assert z['force'][u][m]['move']==u
    z['continuations'][u]=continue14(cl['D'],p,u)
 return z
if __name__=='__main__':
 pin(10)
 with ExitStack() as stack,teacher() as e:
    cl=clients(stack)
    if not (root14/'example/june.json').exists():
        p=data('test.json')['records_selected'][38]['moves']
        save('example/june.json',study(e,cl,p,['d4c5','b2b3'],dict(old='test38')))
    g=loadset('DC')
    for goal,name in [(1,'win'),(.5,'draw'),(0,'loss')]:
        file='example/'+name+'.json'
        if (root14/file).exists():continue
        j=next(i for i,t in enumerate(g) if t['score']==goal)
        t=g[j];s=t['start'];u=t['moves'];trace=[]
        for k in range(s,min(len(u),s+60)):
            b=board(u[:k]);top=label(e,b,12000)
            v=top['pv'][0]
            if v==u[k]:continue
            alt={q:label(e,b,12000,q) for q in (v,u[k])}
            loss=alt[v]['cp']-alt[u[k]]['cp']
            trace.append(dict(k=k,loss=loss,move=u[k],best=v,free=top,forced=alt))
        y=max(trace,key=lambda r:r['loss'])
        save(file,study(e,cl,u[:y['k']],[y['move'],y['best']],dict(game=j,index=t['index'],white=t['white'],score=goal,trace=trace)))
        print(name,j,t['index'],y['k'],y['move'],y['best'],flush=True)
