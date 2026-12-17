"""Live decision scans and forced-candidate teacher probes. One process per model."""
from lib import *
from contextlib import ExitStack
from features import both,names
models=['A','B','C','D','K','H','Pawn','King','Piece','File']
groups={'Pawn':(7,11),'King':(13,17),'Piece':(4,7),'File':(11,13)}
def explain(b,moves):
 def features(q):return [x-y for x,y in zip(*both(q,b.turn))]
 z={'root':features(b)}
 for m in moves:
    q=b.copy();q.push_uci(m);z[m]=features(q)
 return z
def readings(cl,p,who,deep=False):
 tests={m:{} for m in who}
 for mode,limit in [('d','depth 4'),('n','nodes 30000'),('t','movetime 12'),('more','movetime 16'),('twice','movetime 24'),('work','movetime 12'),('deep','depth 5')]:
    for m in who[::(-1 if mode in ('more','n','work') else 1)]:
        if m in groups and mode!='d' or mode in ('more','twice','deep') and m not in ('C','D','H'):continue
        c=cl[m];c.set(Diagnostics=str(mode in ('work','n')).lower())
        tests[m][mode]=query(c,p,limit)
 for a,v in [('A','B'),('D','H')]:
    if v in tests and a in tests:
        for k in ('d','n'):
            def sig(m):
                t=tests[m][k]
                return (t['move'],[(z['score'],z['pv'],z['n']) for z in t['iters']])
            assert sig(a)==sig(v)
 return tests
def assess(e,p,tests,other=()):
 b=board(p)
 moves=set(other)|{v['move'] for d in tests.values() for k,v in d.items() if k!='work'}
 free={n:label(e,b,n) for n in (12000,60000)}
 moves.update(x['pv'][0] for x in free.values())
 choices=sorted(moves)
 return dict(path=p,tests=tests,x=explain(b,choices),labels={n:dict(free=v,forced={m:label(e,b,n,m) for m in choices}) for n,v in free.items()})
def clients(stack):
 cl={}
 for m in models:
    c=cl[m]=stack.enter_context(Client(binary(m)));use(c,m);c.query('startpos','depth 4')
 return cl
if __name__=='__main__':
 pin(4)
 rng=random.Random(142)
 with ExitStack() as stack,teacher() as e:
    cl=clients(stack)
    for arm in ('main','second'):
        rows=book(arm)
        for i in range(len(rows)-40,len(rows)):
            f=f'probe/{arm}{i}.json'
            if (root14/f).exists():continue
            p=rows[i]['moves']
            t=readings(cl,p,rng.sample(models,len(models)))
            save(f,assess(e,p,t))
            if i%10==9:print(arm,i,flush=True)
