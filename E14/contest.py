"""Replay PGNs and price direct comparisons. No transitive estimates."""
from lib import *
import math,re
from collections import Counter
from statistics12 import summary,rating
from math import sqrt
series='solo cross external DC CA DK DA HD visit repeat slow Csf Dsf'.split()
def loadset(name):
 gs=[]
 for k,p in enumerate(sorted((root14/'games').glob(name+'-*'))):
    cfg=get('config/'+p.name+'.json')
    meta=get('games/'+p.name+'/run.json')
    assert cfg==meta['config'] and cfg['pins']==meta['hashes']
    _,g=gameset(p)
    for i,t in enumerate(g):
        t.update(lane=k,reverse=cfg['reverse']^(i//20%2==1))
    gs+=g
 return gs
def ci(x,z=1.96):
 m=st.mean(x);d=z*st.stdev(x)/sqrt(len(x))
 return [m-d,m+d]
def clock(g,w):
 dep=[];ms=[];nodes=[];flags=outside=can=castle=0
 for v in g:
    b=chess.Board();seen=False
    for j,m in enumerate(v['moves']):
        if j>=v['start'] and b.turn==(v['white']==w):
            h=re.search(r'/(\d+) ([0-9.]+)s, .*n=(\d+)',v['tags'][j])
            if h:dep.append(int(h[1]));ms.append(float(h[2]));nodes.append(int(h[3]))
            if not seen and any(b.generate_castling_moves()):
                seen=True;can+=1;castle+=b.is_castling(chess.Move.from_uci(m));outside+=m in ('a2a4','h2h4','a7a5','h7h5')
        b.push(chess.Move.from_uci(m))
 return dict(moves=len(ms),depth=st.mean(dep),seconds=sum(ms),nodes=sum(nodes),opportunities=can,castle=castle,edge=outside)
def contest(name,g):
 a=g[::2];pairs=[[u['score'],v['score']] for u,v in zip(a,g[1::2])]
 x=[sum(p)/2 for p in pairs]
 fam=[v['family'] for v in a]
 assert len(set(v['index'] for v in a))==len(a)
 o=summary(pairs,fam)
 z=2.692 if name in 'CA DK DA HD visit repeat slow'.split() else 1.96
 interval=ci(x,z)
 def splits(key):
    return {str(k):st.mean(v['score'] for v in g if v[key]==k) for k in sorted(set(v[key] for v in g))}
 n=len(x)
 clusters=[sum(t-o['score'] for t,k in zip(x,fam) if k==v) for v in sorted(set(fam))]
 l=len(clusters);se=math.sqrt(l/(l-1)*sum(c*c for c in clusters))/n
 fail=[v['reason'] for v in g if re.search('illegal|time|crash|disconnect|stall|connection',v['reason'],re.I)]
 o.update(interval=interval,z=z,eloCI=[rating(t) for t in interval],pairs=pairs,ids=[v['index'] for v in a],familiesList=fam,
          cluster=[o['score']+h*se for h in [-1.96,1.96]],lanes=splits('lane'),color=splits('white'),order=splits('reverse'),
          clock=[clock(g,w) for w in ['Janus','Control']],ends=dict(Counter(v['reason'] for v in g)),fail=fail)
 return o
def paired(o,u,v):
 def ix(n):return {i:sum(p)/2 for i,p in zip(o[n]['ids'],o[n]['pairs'])}
 a,b=ix(u),ix(v);x=[a[i]-b[i] for i in sorted(a.keys()&b.keys())]
 return dict(mean=st.mean(x),interval=ci(x),n=len(x))
if __name__=='__main__':
 pin(10)
 out={}
 for name in series:
    if 'ready' in sys.argv and not all((root14/'games'/p.stem/f'b{((j-i-1)//10)*10:03}'/'done').exists() for p in (root14/'config').glob(name+'-*.json') for i,j in [json.load(open(p))['slice']]):break
    f='results/'+name+'.json'
    if (root14/f).exists() and 'again' not in sys.argv:r=get(f)
    else:
        r=contest(name,loadset(name))
        save(f,r)
    out[name]=r
    print(name,r['wdl'],r['penta'],round(r['score'],4),[round(a,4) for a in r['interval']],r['fail'],flush=True)
 if len(out)==len(series):save('paired.json',{u+v:paired(out,u,v) for u,v in [('slow','repeat'),('Dsf','Csf'),('DA','CA'),('DK','visit')]})
