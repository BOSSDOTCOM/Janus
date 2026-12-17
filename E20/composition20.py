"""Post-lock descriptive depth accounting. The current board is the product of previous play."""
from evidence20 import *
import chess.pgn,re
from formats import material
def cat(n,edges):
    return next((i for i,v in enumerate(edges) if n<=v),len(edges))
def tally():
    # depth, ms, moves, past clock, material balance are all relative to the player on turn.
    roster={(x['tag'],x['slot']):x for x in obj('checks/protected-ledger.json')}
    totals=defaultdict(Counter)
    clocks=defaultdict(Counter)
    starts=defaultdict(Counter)
    pattern=re.compile(r'/(\d+) (\d+\.\d+)s, tl=(-?\d+\.\d+)s, latency=')
    for ix,f in enumerate(sorted((R/'protected/games').glob('*/*/games.pgn'))):
        tag=f.parent.parent.name
        with f.open(encoding='utf8') as pgn:
            for j in range(20):
                slot=j+2*int(f.parent.name[1:])
                q=roster[tag,slot]
                opp=q['contrast']
                g=chess.pgn.read_game(pgn)
                assert not g.errors
                b=g.board()
                funds=[506,506]
                count=0
                for i,child in enumerate(g.mainline()):
                    if child.comment!='book':
                        d,t,ts=pattern.search(child.comment).groups()
                        d=int(d);t=round(1000*float(t));ts=round(1000*float(ts))
                        player=0 if b.turn==q['white'] else 1
                        money=funds[player]
                        funds[player]=money-t+6
                        if ts:
                            assert ts==funds[player]-(6 if funds[player]<6 else 0)
                        mat=material(b)
                        moves=b.legal_moves.count()
                        high=b.is_check()
                        assert moves>0
                        size=b.occupied.bit_count()
                        lv=cat(moves,[1,4,9,19,29,39,49])
                        side=cat(mat,[-301,-100,99,300])
                        full=cat(size,[6,12,18,24])
                        bal=cat(money,[30,120,300])
                        obs=(1,d,t,moves,money,mat,int(high),size)
                        key=opp,player
                        for n,x in enumerate(obs):totals[key][n]+=x
                        if not count:
                            for n,x in enumerate(obs):starts[key][n]+=x
                        for label,v in [('legal',lv),('material',side),('remaining',full),('funds',bal),('checked',int(high)),('time',cat(count,[0,9,39,79,139])),
                                        ('joint',f'{lv}.{full}.{bal}.{side}.{int(high)}')]:
                            c=clocks[opp,player,label,str(v)]
                            c[0]+=1
                            c[1]+=d
                        count+=1
                    b.push(child.move)
                assert i+1==q['plies']
            assert chess.pgn.read_game(pgn) is None
        if ix%120==119:print(utc(),ix+1,'/960 PGNs',flush=True)
    def vector(c):
        return dict(n=c[0],**{k:c[j]/c[0] for j,k in enumerate(['','depth','time','legal','funds','material','check','size']) if j})
    report={}
    registered=obj('results/games.json')
    for opp in ['H','Additive']:
        aside=report[opp]=dict(balance=[],commonStart=[],tables={})
        for who in [0,1]:
            a=totals[opp,who]
            assert [a[i] for i in (0,1,2)]==[registered[opp]['clock'][who]['raw'][name] for name in ('n','depth','time')]
            aside['balance'].append(vector(a))
            aside['commonStart'].append(vector(starts[opp,who]))
        for label in ['legal','material','remaining','funds','checked','time','joint']:
            contrasts=sorted({v for r,w,k,v in clocks.keys() if r==opp and k==label})
            z=[]
            for v in contrasts:
                a,b=[clocks[opp,w,label,v] for w in range(2)]
                p,q=[c[0]/totals[opp,w][0] for w,c in enumerate((a,b))]
                u=a[1]/a[0] if a[0] else None
                w=b[1]/b[0] if b[0] else None
                ok=bool(a[0]*b[0])
                comp=.5*(p-q)*(u+w) if ok else 0
                cond=.5*(p+q)*(u-w) if ok else 0
                remainder=0 if ok else (p*(u or 0)-q*(w or 0))
                z.append(dict(cell=v,N=a[0],X=b[0],nShare=p,xShare=q,nDepth=u,xDepth=w,composition=comp,within=cond,unsupported=remainder))
            out=aside['tables'][label]={s:math.fsum(r[s] for r in z) for s in ['composition','within','unsupported']}
            assert abs(sum(out.values())-(aside['balance'][0]['depth']-aside['balance'][1]['depth']))<1.e-10
            out.update(absentMass=[sum(r[k] for r in z if not r['N']*r['X']) for k in ('nShare','xShare')],rows=z)
        for k in ('material','size','legal','check','funds'):
            assert aside['commonStart'][0][k]==aside['commonStart'][1][k]
    publish('composition.json',report)
    print('PASS 2,100,497 decisions reconciled with all direct totals',flush=True)
if __name__=='__main__':
    pin(0);guard(False);print(utc(),'begin',flush=True);tally()
