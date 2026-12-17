from plan import *
from report import gameset,stats
from collections import Counter
p=root/'E12/matches/wall'
a,g=gameset(p)
def fault(t):return any(k in t['reason'] for k in ['illegal','time','disconnect','stall','crash'])
pairs=[(x,y) for x,y in zip(g[::2],g[1::2]) if not fault(x) and not fault(y)]
loss=Counter(('Janus' if t['score']==0 else 'BBC')+(' time' if 'time' in t['reason'] else ' illegal') for t in g if fault(t))
a['faults']=dict(loss);a['completed']=stats.summary([[x['score'],y['score']] for x,y in pairs],[x['family'] for x,y in pairs]) if pairs else None
print(a['wdl'],a['score'],a['penta'],a['bootstrap'],loss,len(pairs))
if pairs:print(a['completed']['wdl'],a['completed']['score'],a['completed']['bootstrap'])
out=root/'E12/wall.json'
if out.exists():assert json.loads(out.read_text())==a
else:out.write_text(json.dumps(a,indent=1))
