"""Exploratory adversarial check, separate from main study. Two illustrative high-conflict pairs."""
from arena18 import *
import itertools
def check(fresh=False):
 cases=rd('results/certificate.json')['cases'];idx=rd('map.json');W=rd('models.json')
 live=['H']+sorted(set(r['Shallow60'] for r in idx.values())|set(r['Stable60'] for r in idx.values())|{r[t] for r in idx.values() for t in ['Deep900','Stable900','Shallow900'] if t in r})
 summaries=[];analyst=[]
 if fresh:
    with teacher() as e:
        for p in cases:
            analyst.append([forced(e,board(p[t]['r']['path']),set(p[t]['r']['moves']),[180000,600000]) for t in ['u','v']])
    write18('challenge.json',analyst)
 else:analyst=rd('challenge.json')
 for i,p in enumerate(cases):
    # Brute force, no use of max-plus DP. Vary every contributing coordinate.
    a,b=[[(1 if p[t]['target']>0 else -1)*x for x in p[t]['r']['B']] for t in ['u','v']]
    opts=[range(w-2*r,w+2*r+1) if x or y else [w] for w,r,x,y in zip(prior,radius,a,b)]
    tests=[(sum(x*y for x,y in zip(a,w)),sum(x*y for x,y in zip(b,w))) for w in itertools.product(*opts)]
    assert max(min(v) for v in tests)==p['bestMinimum']<1 and [max(v) for v in zip(*tests)]==p['individual']
    v=[];solutions=[];flips=0
    for model in live:
        w=W.get(model,prior)
        with ExitStack() as stack:
            c=open18(stack,model)
            r=[]
            for j,t in enumerate(['u','v']):
                row=p[t]['r'];path=row['path']
                h=last(query(c,path,'depth 3'));start=[last(query(c,path,'depth 3 searchmoves '+m)) for m in row['moves']]
                g=start[0]['score']-start[1]['score'];sign=1 if p[t]['target']>0 else -1
                flips+=((g>0)-(g<0))!=((dot(row['B'],w)>0)-(dot(row['B'],w)<0))
                r.append(dict(model=model,choice=h['pv'][0],raw=g,hit=g*sign>0,fixed=dot(row['B'],w),pv=[q['pv'] for q in start]))
            v.append(r)
            if all(z['hit'] for z in r):solutions.append(model)
    gaps=[]
    for j,t in enumerate(['u','v']):
        u,w=p[t]['r']['moves'];gaps.append([[n,z['forced'][u]['cp']-z['forced'][w]['cp'],z['free']['pv'][0]] for n,z in analyst[i][j].items()])
    print(i,len(tests),len(v),solutions,flips,gaps,flush=True)
    summaries.append(dict(vertices=len(tests),changes=flips,players=v,solutions=solutions,gaps=gaps))
 write18('results/challenge.json',summaries)
if __name__=='__main__':check('live' in sys.argv)
