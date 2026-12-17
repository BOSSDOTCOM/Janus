from lib import *
from contextlib import ExitStack
pin(4)
def signature(q):return [q['move'],[(e['d'],e['kind'],e['score'],e['pv'],e['n']) for e in q['iters']]]
def measure(arm,start,n,dep,models,passes,layout,f):
 with ExitStack() as stack:
    clients={m:stack.enter_context(Client(base/f'out/e14/{layout}.exe' if m not in ['A','B','C','D'] else binary(m))) for m in models}
    for m,c in clients.items():use(c,m);c.query('startpos','depth 4')
    rng=random.Random(140);z=[]
    for i in range(start,start+n):
        path=book(arm)[i]['moves']
        order=rng.sample(models,len(models))
        for j in range(passes):
            res={m:query(clients[m],path,dep) for m in order[::(-1 if j%2 else 1)]}
            for group in [('D','Local','H','X'),('K','Tax'),('A','B')]:
                assert len({str(signature(res[m])) for m in group if m in res})<=1
            z.append([i,j,res])
    save(f,z)
    print(f,{m:round(sum(t[m]['wall'] for i,j,t in z),2) for m in models},flush=True)
if __name__=='__main__':
 if 'gate' in sys.argv:measure('pilot',0,48,'depth 4',['K','Tax','D','Local'],4,'new','gate.json')
 elif 'select' in sys.argv:measure('pilot',0,60,'depth 4',['K','Tax','D','Local','H','X','C','A'],4,'new','select.json')
 else:
    for a,n in [('main',500),('second',180)]:
        for l in ('new','align'):
            measure(a,n-40,40,'depth 5',['D','Local','H','X','C','K','A','Tax'],2,l,'bench/'+a+l+'.json')
