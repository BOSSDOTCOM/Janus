from core15 import *
from collections import Counter,defaultdict
from statistics12 import rating
import re
sys.path.insert(0,str(here))
from arena import fc
frozen='solo pilot HC slow cross common Hsf Csf'.split()
learned='BTFT BTH FTH'.split()
def interval(x,z=1.96):
 avg=st.mean(x);d=z*st.stdev(x)/math.sqrt(len(x))
 return [avg-d,avg+d]
def checkassignment(games,order):
 assert len(games)==len(order)*2 and len(set(order))==len(order)
 for i,(p,q) in enumerate(zip(games[::2],games[1::2])):
    assert p['white']!=q['white'] and p['index']==q['index']==order[i]
def identity(cfg):
 assert cfg['players']==[side(m,n) for m,n in zip(cfg['models'],['Janus','Control'])]
 assert cfg['manager']==fc
 for path,digest in cfg['pins'].items():
    if Path(path).exists():assert sha(path)==digest
    else:assert path in get('pins.json') and get('pins.json')[path]==digest
def raw(name,target):
 complete=[];bin0=Counter();seen=[];clock=[];logs=[];duration=[];notes=[]
 for lane,p in enumerate(sorted((here/'games').glob(name+'-*'))):
    meta=json.load(open(p/'run.json'))
    cfg=read('config/'+p.name+'.json');identity(cfg)
    assert meta['config']==cfg and cfg['pins']==meta['hashes']
    assert cfg['cpus']==str(2*lane+2)
    order=list(range(*cfg['slice']))
    random.Random(cfg['seed']).shuffle(order)
    assert meta['order']==order
    seen+=order
    _,g=gameset(p)
    for j in range(0,len(order),10):
        b=p/f'b{j:03}';agents=cfg['players'][::-1 if cfg['reverse']^(j//10%2==1) else 1]
        args=json.load(open(b/'args.json'))
        assert args[-2:]==['-use-affinity',cfg['cpus']] and args[args.index('-each')+1]==cfg['limits'][0]
        assert args[0].endswith(str(Path(fc)))
        pos=1
        for a in agents:
            assert args[pos]=='-engine' and args[pos+1].endswith(str(Path(a['cmd'])))
            assert args[pos+2:pos+3+len(a['args'])]==['name='+a['name'],*a['args']]
            pos+=3+len(a['args'])
        log=(b/'manager.log').read_text(errors='replace')
        notes.extend(line for line in log.splitlines() if re.search('warning|error|crash|disconnect|stall|illegal|timeout',line,re.I))
        played=sorted(re.findall(r'^Finished game (\d+) \((\w+) vs (\w+)\): (\S+) \{(.*?)\}',log,re.M),key=lambda z:int(z[0]))
        tc=cfg['limits'][0][3:]
        original=(b/'games.pgn').read_text()
        assert re.findall(r'^\[TimeControl "(.*?)"\]',original,re.M)==[tc]*len(played)
        duration+=re.findall(r'^\[GameDuration "(.*?)"\]',original,re.M)
        for t,(num,w,d,r,why) in enumerate(played):
            assert w==agents[t%2]['name'] and int(num)==t+1
            v=g[2*j+t];assert v['index']==order[j+t//2] and v['white']==w
            pts={'1-0':2,'0-1':0,'1/2-1/2':1}[r]
            if w=='Control':pts=2-pts
            logs.append(pts)
            if t%2:bin0[pts+logs[-2]]+=1
            v.update(lane=lane,first=agents[0]['name']=='Janus',block=j//10)
            bad=bool(re.search('illegal|time|crash|stall|connect',why,re.I))
            target.append(('*' if bad else r)+' '+' '.join(v['moves']))
            for i,tag in enumerate(v['tags'][v['start']:],v['start']):
                u=re.search(r'/(\d+) ([0-9.]+)s, tl=(-?[0-9.]+)s, .*n=(\d+)',tag)
                if u:clock.append((int((w=='Janus')!=(i%2==0)),int(u[1]),float(u[2]),float(u[3]),int(u[4])))
    complete+=g
 checkassignment(complete,seen)
 assert len(complete)==len(logs)
 x=[(a['score']+b['score'])/2 for a,b in zip(complete[::2],complete[1::2])]
 hist=[x.count(j/4) for j in range(5)]
 assert hist==[bin0[j] for j in range(5)]
 n=len(x);mu=st.mean(x)
 z=2.242 if name in ('BTFT','BTH') else 1.96
 ci=interval(x,z)
 # second calculation from manager-only cell moments
 m=sum(i*c for i,c in bin0.items())/(4*n)
 var=sum(c*(i/4-m)**2 for i,c in bin0.items())/(n-1)
 assert abs(m-mu)<1e-12 and abs(m+z*math.sqrt(var/n)-ci[1])<1e-12
 def split(key):return {str(k):st.mean(u['score'] for u in complete if u[key]==k) for k in sorted(set(u[key] for u in complete))}
 families=defaultdict(list)
 for g,q in zip(complete[::2],x):families[g['family']].append(q)
 omit=[(sum(x)-sum(a))/(n-len(a)) for a in families.values() if len(a)<n]
 rng=random.Random(151);B=5000
 samplebs=sorted(sum(rng.choices(x,k=n))/n for _ in range(B))
 groups=[(sum(a),len(a)) for a in families.values()]
 cluster=[]
 for _ in range(B):
    points,sizes=zip(*rng.choices(groups,k=len(groups)))
    cluster.append(sum(points)/sum(sizes))
 cluster.sort()
 clocks=[]
 for side0 in (0,1):
    q=[r for r in clock if r[0]==side0]
    clocks.append(dict(n=len(q),elapsed=sum(p[2] for p in q),nodes=sum(p[4] for p in q),depth=st.mean(p[1] for p in q),minLeft=min(p[3] for p in q)))
 o=dict(n=n,hist=hist,wdl=[logs.count(v) for v in [2,1,0]],p=mu,interval=ci,z=z,elo=rating(m),eloCI=list(map(rating,ci)),variance=var,
        lane=split('lane'),color=split('white'),first=split('first'),boot=[samplebs[124],samplebs[-125]],cluster=[cluster[124],cluster[-125]],
        omitted=[min(omit),max(omit)] if omit else [],families=len(groups),scores=dict(zip(seen,x)),clock=clocks,
        ends=dict(Counter(g['reason'] for g in complete)),messages=dict(Counter(notes)),tags=sum(len(g['moves'])-g['start'] for g in complete))
 print(name,n,hist,o['wdl'],round(mu,4),[round(a,3) for a in ci],sum(o['ends'].values()),len(notes),flush=True)
 put('results/'+('pilotGames' if name=='pilot' else name)+'.json',o)
 return o
def compare(o,p):
 a,b=o['scores'],p['scores']
 x=[a[k]-b[k] for k in sorted(a.keys()&b.keys())]
 return dict(n=len(x),mean=st.mean(x),interval=interval(x))
def run(kind):
 target=[]
 names=frozen if kind=='frozen' else learned
 t={name:raw(name,target) for name in names}
 if kind=='frozen':put('results/matched.json',dict(clock=compare(t['slow'],t['cross']),outside=compare(t['Hsf'],t['Csf'])))
 judge=base/'out/judge15.exe'
 sp.run(['clang++','-std=c++20','-O2','-DCORE_PORTABLE','E12/audit/games.cpp','-o',judge],check=True)
 sp.run([judge],input='\n'.join(target)+'\n',text=True,check=True)
if __name__=='__main__':
 pin(0)
 for a in sys.argv[1:]:run(a)
