"""Emit only paths reaching a positive decision from an already fitted model."""
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
tree=json.loads((p/'model.json').read_text())['nodes']
features="depth men pawns check material legal captures queen absScore shift changed nodes gen cut firstRate ttRate spread tipCapture".split()
def positives(i,path):
    t=tree[i]
    if 'act' in t:
        if t['act']:yield path
        return
    for k,op in [('left','<='),('right','>')]:
        yield from positives(t[k],path+[(features.index(t['key']),op,t['threshold'])])
plans=[]
for terms in positives(0,[]):
    # Every constraint directly references an integer feature. Keep tightest bounds.
    upper={};lower={}
    for index,op,value in terms:
        if op=='<=':upper[index]=min(upper.get(index,value),value)
        else:lower[index]=max(lower.get(index,value),value)
    parts=[f'x[{i}]<={t}' for i,t in upper.items()]+[f'x[{i}]>{t}' for i,t in lower.items()]
    plans.append('('+' && '.join(parts or ['true'])+')')
(p/'compiled.h').write_text('// Generated from the frozen finite tree by axiom/simplify.py\ninline bool chosen(const Features& x){return '+(' || '.join(plans) or 'false')+';}\n')
