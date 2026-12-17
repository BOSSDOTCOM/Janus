from common import *
cases=data('castle.json')['Janus']
for group in ['all','matched','edge']:
 v=[]
 for i,t in enumerate(cases):
    if group!='all' and (not t['opening'] or group=='edge' and t['move'] not in ['a2a4','h2h4']):continue
    r=data(f'first/{i}.json')
    d=[max(r[n][m]['cp'] for m in t['alts'])-r[n][t['move']]['cp'] for n in ['20000','100000']]
    v.append(d)
 print(group,len(v),[sum(x[j]>0 for x in v) for j in range(2)],sum(min(x)>0 for x in v))
for typ,d in itertools.product(['Material','Positional'],[4,6]):
 a=[(t,data(f'first/{i}.json')[typ]['iters'][d-1]['pv'][0]) for i,t in enumerate(cases) if t['opening']]
 print(typ,d,sum(m in t['alts'] for t,m in a),sum(m in ('a2a4','h2h4') for t,m in a),sum(m==t['move'] for t,m in a))
