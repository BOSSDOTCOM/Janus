"""Exploratory context sensitivity using the same H scores and moves."""
from collect import *
def compare(a):
 stats=Counter();witness=None;examples=[]
 for r in rows16(a)[:1000]:
    leaves=[]
    for u,v in zip(r['select'],r['old']):
        t=v['it']
        assert u['score']==t['score'] and t['pv'][0]==u['pv'][0]
        x=v['x'] if u['pv']==t['pv'] else view(board(r['path']),u)
        leaves.append(x)
        if u['pv']==t['pv']:continue
        stats['pv']+=1;stats['eligible']+=r['ok']
        stats['defense']+=u['pv'][1:2]!=t['pv'][1:2]
        stats['vector']+=x!=v['x']
        if dot(prior,x)!=u['score']:stats['nonstatic']+=1
        if x!=v['x'] and r['ok'] and not witness:witness=[r['slot'],u,t]
    if r['ok']:examples.append(dict(r,context=difference(leaves)))
 right=fit(examples)
 assert right==load('training/'+a+'.json')['results']['Frozen']['w']
 alt=fit(examples,'context')
 return dict(counts=stats,witness=witness,context=alt,isolated=right,different=[names[i] for i,(x,y) in enumerate(zip(right,alt)) if x!=y])
if __name__=='__main__':
 data16={a:compare(a) for a in 'abc'}
 save('results/ties.json',data16)
 for a,r in data16.items():print(a,r['counts'],r['different'],r['witness'][0])
 from auditfit import solve
 pin(0)
 with ExitStack() as s:
    c=client('H',s)
    for a,z in data16.items():
        rows=[]
        for r in rows16(a)[:1000]:
            if any(u['pv']!=v['it']['pv'] for u,v in zip(r['select'],r['old'])):
                both0=select(c,r['path'])
                for m,o,i,q in zip(r['moves'],r['select'],r['old'],both0):
                    assert last(q)['pv']==o['pv']
                    assert last(query(c,r['path'],'depth 3 searchmoves '+m))['pv']==i['it']['pv']
            if r['ok']:
                b=board(r['path'])
                f,h=[view(b,t) for t in r['select']]
                rows.append(([x-y for x,y in zip(f,h)],r['target']))
        assert solve(rows)==z['context']
 print('live context checks and independent refit pass')
