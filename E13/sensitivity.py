"""Secondary sensitivity tests. Inputs fixed before launch, not new acceptance gates."""
from common import *
import math
from collections import defaultdict
pin(8)
# exhaustive reduced adversarial tree max(min(a,b),min(c,d))
for leaves in itertools.product(range(-2,3),repeat=4):
 x,y=min(leaves[:2]),min(leaves[2:])
 if x<y:continue
 r=(x-y)//2+1
 def feasible(k):
    return any(min(a,b)<min(c,d) for a,b,c,d in itertools.product(*[range(u-k,u+k+1) for u in leaves]))
 assert feasible(r) and not feasible(r-1)
print('all 625 two-reply assignments inspected')
for arm in ['main','transfer']:
 a,g=gameset(home/'games'/arm)
 points=[sum(z)/2 for z in a['pairs']]
 groups=defaultdict(list)
 for z,s in zip(g[::2],points):groups[z['family']].append(s)
 v=list(groups.values())
 rng=random.Random(313)
 dist=sorted(sum(map(sum,k))/sum(map(len,k)) for k in (rng.choices(v,k=len(v)) for _ in range(20000)))
 print(arm,'family percentile',dist[249],dist[19749])
 # Exact random sign sum under symmetry around even, preserving tied pairs
 w={0:1}
 for s in points:
    q=int(4*s-2)
    z=defaultdict(int)
    for i,f in w.items():z[i+q]+=f;z[i-q]+=f
    w=z
 threshold=abs(sum(4*s-2 for s in points))
 print('symmetry conditional two-sided',sum(f for i,f in w.items() if abs(i)>=threshold)/sum(w.values()))
 print('blocks by order',*[st.mean(s for j,s in enumerate(points) if j//10%2==v) for v in range(2)])
 # One outcome per pair. Compare immediately castle-eligible and other games.
 eligible=[any(board(t['moves'][:t['start']]).generate_castling_moves()) for t in g[::2]]
 print('scores (eligible,other)',*[st.mean(s for s,t in zip(points,eligible) if t==v) for v in [True,False]])
for arm,k in [('test',64),('rep',50)]:
 z=[data(f'scan/{arm}/{j}.json') for j in range(k)]
 print(arm,'D4 agreement and tie control')
 for m in ['A','D']:
    print(m,'D4 visits',st.mean(r['tests'][m]['d']['iters'][-1]['n'] for r in z),'30k evaluations',st.mean(r['tests'][m]['n']['evals'] for r in z))
 for m in ['C','D','E','F']:
    v=[]
    for r in z:
        weights=r['labels']['40000']['forced'];f=lambda n:weights[r['tests'][n]['t']['move']]['cp']
        v.append(max(-500,min(500,f(m)-f('A'))))
    print(m,'raw delta capped after subtract',st.mean(v), 'median',st.median(v))
