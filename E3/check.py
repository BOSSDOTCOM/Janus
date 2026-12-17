"""Independent E3 scalar oracle. Invoke python check.py primary.json in E3."""
import json
import sys
from collections import defaultdict, Counter
from itertools import product

X, E = range(512), range(18)


def unpack(x):
    return tuple(x // z % k for z,k in [(1,4),(4,4),(16,4),(64,2),(128,2),(256,2)])


def pack(fields):
    return sum(a*b for a,b in zip(fields,[1,4,16,64,128,256]))


def observe(x):
    cells=unpack(x)
    first=[]
    for start in (0,1):
        first.append(next((j for j in (start,2) if cells[j]),None))
    f=sum(i is not None and cells[i]==2+cells[3] for i in first)
    return dict(V=int(first[0]==2),N={None:0,0:1,2:2}[first[0]],F=f)


def apply(x,e):
    s=list(unpack(x))
    if e<12:
        i,v=divmod(e,4)
        s[i]=v
    elif e==12:
        if min(s[0],s[2])==0:
            return False,x
        s[2],s[0]=s[0],0
    elif e==13: s[3]=1-s[3]
    elif e==14: s[3]=s[4]
    elif e==15: s[4]=0
    elif e==16: s[4]=1
    elif e==17: s[5]=1-s[5]
    return True,pack(s)


def log(x,e,ok):
    if not ok: return ()
    i=e//4 if e<12 else {12:2,14:3,15:4,16:4}.get(e)
    return () if i is None else (unpack(x)[i],)


def undo(z,e,ok,memory):
    s=list(unpack(z))
    if ok:
        if e<12: s[e//4],=memory
        elif e==12: s[0],s[2]=s[2],memory[0]
        elif e==13: s[3]=1-s[3]
        elif e==14: s[3],=memory
        elif e in (15,16): s[4],=memory
        elif e==17: s[5]=1-s[5]
    return pack(s)


OBS=[observe(x) for x in X]
NEXT=[[apply(x,e) for e in E] for x in X]


def prediction(k,x):
    a,_,c,g,r,_=unpack(x)
    return x%256 if k=='F' else (bool(a),bool(c))


def separations(k,x,z):
    # An analytical certificate is in Review.md. Find short witnesses on failure.
    for n in range(5):
        for word in product(E,repeat=n):
            a,b=x,z
            for e in word:
                va,a=NEXT[a][e]
                vb,b=NEXT[b][e]
                if va!=vb: return list(word)
            if OBS[a][k]!=OBS[b][k]: return list(word)
    return None


def structure(k,m):
    y=[o[k] for o in OBS]
    graph=[0]*9
    for i in range(9):
        a=1<<i
        for j in range(i):
            b=1<<j
            if any(y[x]^y[x^a]^y[x^b]^y[x^a^b] for x in X):
                graph[i]|=b
                graph[j]|=a
    assert graph==m['adjacency'],('interaction',graph)
    left=set(m['support'])
    blocks=[]
    while left:
        stack=[left.pop()]
        for i in stack:
            more={j for j in left if graph[i]>>j&1}
            stack.extend(more)
            left-=more
        blocks.append(sorted(stack))
    assert sorted(blocks)==sorted(map(sorted,m['components'])),('decomposition',blocks)


def walk(m,x,root):
    cost=0
    while root>1:
        bit,lo,hi=m['bdd'][root]
        root=hi if x>>bit&1 else lo
        cost+=1
        assert cost<=9
    assert root in (0,1)
    return root,cost


def audit(k,m):
    cls=m['classes']
    assert len(cls)==512
    assert set(cls)==set(range(len(m['decode'])))
    assert all(len(m[t])==len(m['decode']) and all(len(row)==18 for row in m[t])
               for t in ['update','enabled','guard'])
    assert len(m['derivatives'])==9
    derived=[]
    for i in range(9):
        dif=[OBS[x][k]!=OBS[x^(1<<i)][k] for x in X]
        if dif!=m['derivatives'][i]:
            x=next(x for x in X if dif[x]!=m['derivatives'][i][x])
            raise AssertionError(('derivative',i,x,x^(1<<i)))
        if any(dif): derived.append(i)
    assert sorted(m['support'])==derived
    structure(k,m)
    assert sorted(m['closure'])==[i for i in range(9) if any(
        prediction(k,x)!=prediction(k,x^(1<<i)) for x in X)]
    predicted=[prediction(k,x) for x in X]
    for x in X:
        for z in range(x):
            if (cls[x]==cls[z])!=(predicted[x]==predicted[z]):
                raise AssertionError(('partition',z,x,separations(k,z,x)))
    counters=Counter()
    for x in X:
        u=cls[x]
        assert OBS[x][k]==m['y'][x]==m['decode'][u],('observation',x)
        assert sum(walk(m,x,r)[0]<<i for i,r in enumerate(m['output_roots']))==OBS[x][k]
        for i,r in enumerate(m['derivative_roots']):
            assert walk(m,x,r)[0]==m['derivatives'][i][x]
        for e in E:
            ok,y=NEXT[x][e]
            assert m['enabled'][u][e]==ok,('validity',x,e)
            assert m['update'][u][e]==cls[y],('successor',x,e)
            hold=OBS[x][k]==OBS[y][k]
            assert hold==m['guard'][u][e]==m['exact'][x][e],('guard',x,e)
            assert not m['cheap'][x][e] or hold,('cheap',x,e)
            answer,n=walk(m,x,m['guard_roots'][e])
            assert answer==hold and (hold and n<=2)==m['cheap'][x][e],('diagram',x,e)
            assert (n,min(n,2))==(m['exact_cost'][x][e],m['cheap_cost'][x][e]),('read count',x,e,n)
            counters['cheap']+=m['cheap'][x][e]
            if not ok: counters['reject']+=1
            counters['unchanged' if cls[y]==u else 'hidden' if hold else 'changed']+=1
    for x in X:
        u=cls[x]
        for e in E:
            ok,y=NEXT[x][e]
            for h in E:
                valid,z=NEXT[y][h]
                q=m['update'][m['update'][u][e]][h]
                assert q==cls[z] and m['decode'][q]==OBS[z][k],('two-step',x,e,h)
                assert m['enabled'][m['update'][u][e]][h]==valid,('two-step status',x,e,h)
    return dict(counters,classes=len(m['decode']),pairs=len(X)*(len(X)-1)//2,
                support=derived,closure=m['closure'],edges=len(X)*len(E),
                two_step=len(X)*len(E)**2)


def restoration():
    counts=[]
    for e in E:
        fibers=defaultdict(list)
        for x in X:
            ok,y=NEXT[x][e]
            fibers[ok,y].append(x)
            first=log(x,e,ok)
            assert undo(y,e,ok,first)==x
            for h in E:
                valid,z=NEXT[y][h]
                recovered=undo(z,h,valid,log(y,h,valid))
                assert recovered==y and undo(recovered,e,ok,first)==x
        counts.append(max(map(len,fibers.values())))
    assert counts==12*[4]+[3,1,2,2,2,1]
    return counts


def faults(data):
    """Nine faults injected into submitted artifacts. Three semantic negative controls."""
    rejected={}
    def kill(tag,k,path,new):
        c=data[k]
        for p in path[:-1]: c=c[p]
        old=c[path[-1]]
        c[path[-1]]=new
        try:
            audit(k,data[k])
        except AssertionError as exc:
            assert exc.args,('unexpected reason',tag)
            rejected[tag]=exc.args[0]
        else: raise AssertionError(('survived',tag))
        finally: c[path[-1]]=old
    f=data['F']
    C=f['classes']
    kill('missing blocker','V',['derivatives',0,16],False)
    kill('replacement','F',['update',C[18],12],C[16])
    kill('ignore hidden gate','F',['update',C[0],13],C[0])
    kill('conditional validity','F',['enabled',C[0],12],True)
    kill('merge predictive states','F',['classes',64],C[0])
    kill('unsafe exact skip','N',['exact',0,1],True)
    kill('unsafe conservative skip','N',['cheap',0,1],True)
    kill('split interacting variables','V',['components'],[[0,1],[4,5]])
    kill('unreported guard reads','F',['exact_cost',0,0],0)
    # Logging only position after overwrite cannot distinguish these predecessors.
    assert NEXT[0][0]==NEXT[1][0] and undo(0,0,True,(0,))!=1
    rejected['lost old field']=dict(states=[0,1],edit=0,post=0)
    # Executed bit reads must be metered even if a redundant result is dropped.
    reads=[]
    def probe(z,bit):
        reads.append(bit)
        return z>>bit&1
    post=NEXT[0][2][1]
    probe(post,8)
    declared=0
    assert declared!=len(reads)
    rejected['omitted probe']=dict(x=0,edit=2,post=post,declared=declared,actual=len(reads))
    # V cannot be XOR-separated across near and far cells.
    states=[0,1,16,17]
    truth=[OBS[x]['V'] for x in states]
    assert sum(truth)%2==1
    rejected['false additive split']=dict(states=states,values=truth)
    return rejected


if __name__=='__main__':
    if not __debug__: raise ValueError('Run with Python assertions enabled')
    data=json.load(open(sys.argv[1],encoding='utf-8-sig'))
    counts=restoration()
    for k in 'VNF':
        assert data[k]['preimages']==counts
    result={k:audit(k,data[k]) for k in 'VNF'}
    result['preimages']=counts
    result['negative']=faults(data)
    print(json.dumps(result,indent=2))
