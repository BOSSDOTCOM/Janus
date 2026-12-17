from common import *
pin(4)
with Client(exp) as c,teacher() as e:
 for i,t in enumerate(data('castle.json')['Janus']):
    if not t['opening']:continue
    file=f'factor/{i}.json'
    if (home/file).exists():continue
    b=board(t['path'])
    z={}
    for q in [4,0]:
        for k in random.Random(i).sample(range(8),8):
            c.set(Model=k,Tactical=q)
            z[f'{q}.{k}']=query(c,t['path'],'depth 4')
    a=data(f'first/{i}.json')['Positional']['iters'][3]
    x=z['4.7']['iters'][-1]
    assert all(a[j]==x[j] for j in ['n','pv','score'])
    choices={v['move'] for v in z.values()}|set(t['alts'])
    write(file,dict(probes=z,sf={u:label(e,b,20000,u) for u in sorted(choices)}))
    print(i,flush=True)
