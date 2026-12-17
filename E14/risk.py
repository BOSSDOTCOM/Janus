"""Exploratory symmetric re-labeling after the fresh reversal. No eligibility changes."""
from lib import *
from analysis14 import compare
pin(10)
def rows14():
 for a in ('main','second'):
    for z in get(a+'Summary.json')['t']['rows']:
        if z['c']!=z['d']:yield z
if 'collect' in sys.argv:
 with teacher() as e:
    for z in rows14():
        k=z['key'];f='extra/'+k+'.json'
        if (root14/f).exists():continue
        b=board(get('probe/'+k+'.json')['path'])
        save(f,{m:label(e,b,200000,m) for m in [z['c'],z['d']]})
out={}
for a in ('main','second'):
 rows=[]
 for z in rows14():
    k=z['key']
    if not k.startswith(a):continue
    raw=get('extra/'+k+'.json')
    rows.append(dict(z,low=z['D']-z['C'],D=raw[z['d']]['cp'],C=raw[z['c']]['cp']))
 stats=compare(rows)
 print(a,stats)
 out[a]=dict(conditional=stats,rows=rows)
save('risk.json',out)
