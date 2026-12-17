"""Finite labels, all toggles. No ray-specific inputs."""
def number(items):
    ids={}
    return tuple(ids.setdefault(x,len(ids)) for x in items)

def width(y):
    n=len(y).bit_length()-1
    assert n>=1 and 1<<n==len(y) and all(type(i) is int for i in y)
    return n

def projection(y):
    edges={}
    for i in range(width(y)):
        for x,v in enumerate(y):
            z=x^(1<<i)
            if v!=y[z]:
                edges[i]=(x,z)
                break
    # Shrink projection counterexamples to adjacent contrasting inputs.
    keep=checks=0
    trace=[]
    while True:
        seen={}
        for z,v in enumerate(y):
            checks+=1
            x=seen.setdefault(z&keep,z)
            if y[x]!=v:
                a=x
                while a!=z:
                    b=(a^z)&-(a^z)
                    if y[a]!=y[a^b]:
                        trace.append([x,z,a,a^b,b.bit_length()-1])
                        keep|=b
                        break
                    a^=b
                break
        else:
            assert keep==sum(1<<i for i in edges)
            return edges,trace,checks

def refine(y):
    n=width(y)
    layers=[number(y)]
    while True:
        c=layers[-1]
        new=number((v,*(c[x^(1<<i)] for i in range(n))) for x,v in enumerate(c))
        if new==c:
            return layers
        layers.append(new)

def span(rows):
    pivots={}
    for x in rows:
        while x:
            i=x.bit_length()-1
            if i not in pivots:
                pivots[i]=x
                break
            x^=pivots[i]
    return list(pivots.values())

def spectrum(y):
    a=list(y)
    for i in range(width(a)):
        h=1<<i
        for j in range(0,len(a),2*h):
            for k in range(j,j+h):
                a[k],a[k+h]=a[k]+a[k+h],a[k]-a[k+h]
    support=[i for i,t in enumerate(a) if t]
    return span(support),len(support)

def code(x,basis):
    return sum(((x&m).bit_count()&1)<<j for j,m in enumerate(basis))

def distinguish(layers,x,z):
    if layers[-1][x]==layers[-1][z]:
        return None
    path=[]
    d=next(k for k,c in enumerate(layers) if c[x]!=c[z])
    for c in reversed(layers[:d]):
        i=next(i for i in range(len(c).bit_length()-1) if c[x^(1<<i)]!=c[z^(1<<i)])
        path.append(i)
        x^=1<<i
        z^=1<<i
    return path

def witnesses(layers):
    examples=[]
    for old,new in zip(layers,layers[1:]):
        seen={}
        for x,k in enumerate(old):
            z=seen.setdefault(k,x)
            if new[z]!=new[x]:
                examples.append([z,x,distinguish(layers,z,x)])
                break
    return examples

def machine(y,c):
    n=width(y)
    reps=[None]*(max(c)+1)
    for x,k in enumerate(c):
        reps[k]=x
    decode=[y[x] for x in reps]
    update=[[c[x^(1<<i)] for i in range(n)] for x in reps]
    guards=[[decode[j]==decode[k] for j in row] for k,row in enumerate(update)]
    return decode,update,guards

def stats(y,c):
    cells={}
    changed=hidden=0
    n=width(y)
    for x,v in enumerate(y):
        for i in range(n):
            z=x^(1<<i)
            changed+=v!=y[z]
            hidden+=v==y[z] and c[z]!=c[x]
            cells.setdefault((v,i),set()).add(y[z])
    return dict(changed=changed,hidden=hidden,visible_cells=len(cells),
                sure_hold=sum(a=={v} for (v,i),a in cells.items()),
                sure_change=sum(v not in a for (v,i),a in cells.items()),
                needs_information=sum(len(a)>1 for a in cells.values()),
                ambiguous_guard=sum(v in a and len(a)>1 for (v,i),a in cells.items()))

def infer(y):
    n=width(y)
    edges,trace,checks=projection(y)
    layers=refine(y)
    c=layers[-1]
    basis,support=spectrum(y)
    assert number(code(x,basis) for x in range(len(y)))==c
    decode,update,guards=machine(y,c)
    return dict(n=n,y=y,classes=c,decode=decode,update=update,guards=guards,basis=basis,
                support=support,essential=list(edges),edges=edges,cegis=trace,checks=checks,
                sizes=[max(k)+1 for k in layers],witnesses=witnesses(layers),stats=stats(y,c)),layers
