"""Budgeted conditional labels. No task-specific predicates."""
import json,sys,importlib
from pathlib import Path
from collections import defaultdict,Counter
from functools import cache
from run import Gates,labels,behavior

def synth(s,n,nxt,en):
    # Retain multiplicity when destructive edits collapse several old states.
    @cache
    def tree(pool):
        groups=Counter(s[z] for z in pool)
        if len(groups)==1:return s[pool[0]]
        best=None
        for i in range(n):
            a=tuple(z for z in pool if z&(1<<i))
            if len(a) in (0,len(pool)):continue
            b=tuple(z for z in pool if not z&(1<<i))
            purity=sum(sum(k*k for k in Counter(s[z] for z in g).values())/len(g) for g in (a,b))
            if best is None or purity>best[0]:
                best=purity,i,b,a
        _,i,b,a=best
        return (i,tree(b),tree(a))
    cells=defaultdict(list)
    for x,k in enumerate(s):
        for e,z in enumerate(nxt[x]):
            if en[x][e]:cells[k,e].append(z)
    roots=[[None]*len(nxt[0]) for _ in range(1+max(s))]
    for (k,e),zs in cells.items():
        roots[k][e]=tree(tuple(sorted(zs)))
    tree.cache_clear()
    return roots

def walk(t,z):
    visits=0
    while type(t)!=int:
        j,a,b=t
        t=b if z&(1<<j) else a
        visits+=1
    return t,visits

def evaluate(y,s,roots,nxt,en):
    decode=dict(zip(s,y))
    assert all(decode[k]==v for k,v in zip(s,y))
    total=worst=0
    counts=[0]*4
    writes=0
    distinct=set()
    def visit(t):
        if t is not None and type(t)!=int and t not in distinct:
            distinct.add(t)
            visit(t[1]);visit(t[2])
    for row in roots:
        for t in row:visit(t)
    for x,k in enumerate(s):
        for e,z in enumerate(nxt[x]):
            m,d=walk(roots[k][e],z) if en[x][e] else (k,0)
            assert m==s[z] and decode[m]==y[z]
            total+=d
            worst=max(worst,d)
            writes+=k!=m
            counts[3 if d else 2 if y[z]!=y[x] else 1 if m!=k else 0]+=1
    return dict(reads=total,worst=worst,writes=writes,cases=counts,nodes=len(distinct),
                root_entries=len(roots)*len(roots[0]),decode=list(map(decode.get,range(len(roots)))))

def search(n,module,key):
    g=Gates(n)
    out,edits=module.build(g)
    ys,nxt,en=behavior(g,out,edits)
    y=ys[key]
    records={}
    budget=(len(set(y))-1).bit_length()
    truth=[g.eval(x) for x in range(1<<n)]
    candidates={tuple(labels(y)):['base']}
    if len(set(y))<1<<budget:
        for v in sorted(set(y)):
            for j in range(2,len(g.depth)):
                s=tuple(labels((w,w==v and truth[x][j]) for x,w in enumerate(y)))
                candidates.setdefault(s,[]).append(f'{v}@{j}')
    for s,names in candidates.items():
        roots=synth(s,n,nxt,en)
        rec=evaluate(y,s,roots,nxt,en)
        rec.update(s=s,roots=roots,aliases=names)
        records[names[0]]=rec
    return records

if __name__=='__main__':
    assert __debug__
    n,mod,key,dest=sys.argv[1:]
    records=search(int(n),importlib.import_module(mod),key)
    Path(dest).write_text(json.dumps(records,separators=(',',':')))
    best=min(records,key=lambda k:records[k]['reads'])
    print(len(records),'base reads',records['base']['reads'],'lowest',best,records[best]['reads'])
