"""Input module must provide build(g) returning outputs and edits. See Reproduce.md."""
import json,sys,importlib
from pathlib import Path
from collections import defaultdict
from logic import Gates,symbolic

def labels(rows):
    ids={}
    return [ids.setdefault(r,len(ids)) for r in rows]

def black(y,nexts,enabled):
    c=labels((v,tuple(row)) for v,row in zip(y,enabled))
    rounds=[max(c)+1]
    while True:
        new=labels((c[x],*(c[z] for z in row)) for x,row in enumerate(nexts))
        if c==new:break
        c=new
        rounds.append(max(c)+1)
    reps=[c.index(k) for k in range(max(c)+1)]
    return dict(classes=c,rounds=rounds,decode=[y[x] for x in reps],
                update=[[c[z] for z in nexts[x]] for x in reps],
                enabled=[enabled[x] for x in reps],
                guard=[[y[x]==y[z] for z in nexts[x]] for x in reps])

def behavior(g,outputs,edits):
    ys={name:[] for name in outputs}
    nexts=[]
    status=[]
    for x in range(1<<g.n):
        v=g.eval(x)
        for k,out in outputs.items():
            ys[k].append(sum(v[t]<<i for i,t in enumerate(out)))
        row=[]
        status.append([bool(v[t]) for t,m in edits])
        for t,m in edits:
            z=x
            if v[t]:
                for i,node in m.items():
                    z=(z&~(1<<i))|(v[node]<<i)
            row.append(z)
        nexts.append(row)
    return ys,nexts,status

def undo(nexts,status):
    maxima=[]
    for i in range(len(nexts[0])):
        fibers=defaultdict(list)
        logs=[]
        for x,row in enumerate(nexts):
            f=fibers[status[x][i],row[i]]
            logs.append(len(f))
            f.append(x)
        maxima.append(max(map(len,fibers.values())))
        for x,r in enumerate(logs):
            assert fibers[status[x][i],nexts[x][i]][r]==x
    return maxima

def run(n,module):
    g=Gates(n)
    out,edits=module.build(g)
    analyses={k:symbolic(g,bits,edits) for k,bits in out.items()}
    ys,nxt,en=behavior(g,out,edits)
    pre=undo(nxt,en)
    X=range(1<<n)
    results={}
    for k,y in ys.items():
        b,m=analyses[k]
        record=black(y,nxt,en)
        def guards(depth):
            rows=[[b.value(u,x,depth) for u in m['guard_roots']] for x in X]
            return [[bool(v) for v,c in row] for row in rows],[[c for v,c in row] for row in rows]
        exact,ec=guards(None)
        cheap,cc=guards(2)
        deriv=[[bool(b.value(u,x)[0]) for x in X] for u in m['derivative_roots']]
        c=record['classes']
        mask=sum(1<<i for i in m['closure'])
        for x in X:
            assert c[x]==c[x&mask]
            for i,z in enumerate(nxt[x]):
                assert exact[x][i]==(y[x]==y[z])
                assert exact[x][i] or not cheap[x][i]
                assert en[x][i]==en[x&mask][i] and z&mask==nxt[x&mask][i]&mask
        record.update(m,y=y,preimages=pre,exact=exact,cheap=cheap,exact_cost=ec,cheap_cost=cc,
                      derivatives=deriv,bdd=b.nodes)
        print(k,m['support'],m['closure'],record['rounds'],pre)
        results[k]=record
    return results

if __name__=='__main__':
    assert __debug__
    n,module,dest=sys.argv[1:]
    Path(dest).write_text(json.dumps(run(int(n),importlib.import_module(module)),separators=(',',':')))
