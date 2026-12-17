"""Locked development selection via two paired fits. Never examine protected results."""
from validation import *
from formats import NeuralClient,model
import matches20 as arena
def pilot_exe(k):return R/'pilot/bin'/(k+'.exe')
def stage():
 pin(0)
 for k in families:
    t=clock()
    p=deploy(k)
    put(pilot_exe(k),p.read_bytes())
    print(k,sha(p),round(clock()-t,2),flush=True)
def qualification():
 arena.convert('qual')
 for a in ['pilot0','pilot1']:
    for k in families:
        m=picked(a,k)
        with NeuralClient(pilot_exe(k),m) as c:
            for z in obj('../E19/books/dev.json')['records_selected'][:8]:
                q=ask(c,z['moves'],'depth 3');v=q['iters'][-1]
                b=board(z['moves']+v['pv'])
                if not b.is_game_over(claim_draw=True):
                    assert c.model.run(b)[0]*(-1 if len(v['pv'])%2 else 1)==v['score']
        print(a,k,'ready',flush=True)
 labels=list(families);random.Random(2008493).shuffle(labels)
 waves=[]
 for i in range(2):
    for j,k in enumerate(labels):
        a='pilot'+str((i+j)%2)
        waves.append((a+k,a,k,(k,(pilot_exe(k),picked(a,k))),('H',None),50*int(a[-1])))
 arena.schedule('qualification',waves,'qual',201651,10)
def select():
 idx=obj('qualification/schedule.json')
 points=defaultdict(list);secs=0;faults=[];rows=[]
 for w in idx:
    a,k=w['fit'],w['contrast']
    for j in range(5):
        tag=w['tag']+'-'+str(j)
        d=R/'qualification/games'/tag
        c=obj('qualification/config/'+tag+'.json')
        r=obj(d/'checked.json')
        assert r['bundles']==arena.inspect(c,d)
        starts=obj(d/'run.json')['order']
        secs+=r['seconds']
        for i,g in enumerate(arena.headers(d/'b000')):
            x={'1-0':1.,'0-1':0.,'1/2-1/2':.5}[g['Result']]
            y=x if g['White']=='Janus' else 1-x
            rows.append((a,k,tag,i,starts[i//2],y))
            points[k].append(y)
        if 'time forfeit' in (d/'b000/manager.log').read_text().lower():faults.append(tag)
 scores={k:stats.mean(x) for k,x in points.items()}
 assert len(scores)==len(families) and all(len(x)==200 for x in points.values())
 risk={k:stats.mean(obj(picked(a,k).parent/'done.json')['pred']['all']['mse'] for a in ['pilot0','pilot1']) for k in families}
 def winner(nn):
    f=[k for k in families if (k.startswith('N')==nn)]
    m=max(scores[k] for k in f)
    return min((k for k in f if scores[k]+.025+1e-12>=m),key=lambda k:(risk[k],picked('pilot0',k).stat().st_size))
 z=dict(Neural=winner(True),Additive=winner(False),scores=scores,loss=risk,
    pairSD={k:stats.stdev((x+y)/2 for x,y in zip(v[::2],v[1::2])) for k,v in points.items()},
    wins={k:[v.count(x) for x in (1.,.5,0.)] for k,v in points.items()},matches=len(rows),laneSeconds=secs,flagged=faults)
 print(z,flush=True);put('qualification/points.json',rows);put('qualification/winners.json',z)
if __name__=='__main__':globals()[sys.argv[1]]()
