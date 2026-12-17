"""Post-hoc test of a rival explanation for the zero-feature conflicts.
Use first six by hashed ID per group among high-magnitude purchased labels. No promotion test.
"""
from train import *
from arena18 import open18
def collision(live):
 cells=defaultdict(list);sets=rd('selection.json')['long'];idx=rd('map.json')
 counts=Counter();strict=Counter();per=defaultdict(Counter)
 for a in sets:
    for z in records(a,'Stable')[0]:
        if not z.get('ok'):continue
        v=z['r']
        if any(v['B']):continue
        x,y=[board(v['path']+q['it']['pv']) for q in v['old']]
        # Compare legal EP, rights, turn and placement independently of rule-50 / fullmove.
        same=x.board_fen()==y.board_fen()
        k='distinct' if not same else 'state' if x.fen().split()[:4]==y.fen().split()[:4] else 'placement'
        counts[k]+=1;per[a][k]+=1
        if x.fen()==y.fen():strict['fen']+=1
        if abs(z['target'])>=100:cells[k].append((v['game'],a,z))
 if live:
    study=[]
    with teacher() as e:
        for k,rows in sorted(cells.items()):
            for g,a,z in sorted(rows)[:6]:
                r=z['r'];b=board(r['path']);answers=forced(e,b,set(r['moves']),[180000,600000])
                study.append(dict(game=g,fit=a,i=z['i'],kind=k,path=r['path'],choices=r['moves'],pv=[q['it']['pv'] for q in r['old']],target=z['target'],values=answers))
    write18('extra.json',study)
 results=[];metrics=defaultdict(Counter)
 for row in rd('extra.json'):
    k=row['kind'];x,y=row['choices'];t=row['target'];p=row['path'];a=row['fit'];r={}
    for n in ['180000','600000']:
        z=row['values'][n]
        g=z['forced'][x]['cp']-z['forced'][y]['cp']
        metrics[k][n+'consistent']+=int(g*t>0)
        metrics[k][n+'large']+=int(g*t>0 and abs(g)>=100)
        r[n]=g
    for name in ['H','Shallow900','Deep900','Stable900']:
        with ExitStack() as s:
            c=open18(s,idx[a].get(name,name))
            for d in ([3,4,5] if name=='H' else [3]):
                v=[last(query(c,p,f'depth {d} searchmoves '+m)) for m in [x,y]]
                q=last(query(c,p,f'depth {d}'))
                assert all(w['kind']=='cp' for w in v)
                u=v[0]['score']-v[1]['score']
                tag=name+str(d)
                if tag=='H3':assert u==0
                metrics[k][tag+'tie']+=int(u==0)
                metrics[k][tag+'preferred']+=int(u*t>0)
                metrics[k][tag+'outside']+=int(q['pv'][0] not in [x,y])
                r[tag]=dict(gap=u,choice=q['pv'][0],pv=[w['pv'] for w in v])
    results.append(r)
 out=dict(n=counts,byFit=per,full=strict,severe={k:len(v) for k,v in cells.items()},sample=metrics)
 print(out,flush=True)
 write18('results/collisions.json',out|dict(cases=results))
if __name__=='__main__':collision('live' in sys.argv)
