"""Exhaustive scalar transfer audit. Run with no arguments to audit just the task."""
import json,sys
from pathlib import Path
from itertools import combinations
from hashlib import sha256

N=8
X=range(256)
E=range(12)
def require(cond,*info):
    if not cond: raise ValueError(info)

def play(x):
    return 0 if x & 32 else [0,0,1,2][(x >> (2*((x>>4)&1))) & 3]

def apply(x,e):
    slots=[x%4,x//4%4]
    i=x//16%2
    j=1-i
    current,other=slots[i],slots[j]
    if e==0: return True,x^16
    if e==1: return True,x|32
    if e==2: return True,x&~32
    if e==3: return True,x&~64
    if e==4: return True,x|64
    if e==10: return True,x^128
    if e==5 and other<2: slots[j]=2+x//64%2
    elif e==6 and current>=2:
        slots[j]=current
        slots[i]=current-2
    elif e==7 and current>=2: slots[i]-=2
    elif e==8 and current>=2: slots[i]=5-current
    elif e==9 and play(x): return True, (x&~64)+(play(x)-1)*64
    elif e==11 and current==other and current>=2: slots[j]-=2
    else: return False,x
    return True,x//16*16+slots[0]+slots[1]*4

Y=list(map(play,X))
F=[[apply(x,e) for e in E] for x in X]

def check_case():
    import transfer
    class Scalar:
        def __init__(self,x): self.x=[(x>>i)%2 for i in range(N)]
        def AND(self,a,b): return a&b
        def OR(self,a,b): return a|b
        def NOT(self,a): return 1-a
        def XOR(self,a,b): return a^b
    for x in X:
        obs,edits=transfer.build(Scalar(x))
        require(list(obs)==['T'] and obs['T']==[Y[x]%2,Y[x]//2] and len(edits)==len(E),'circuit',x)
        for e,(valid,w) in enumerate(edits):
            z=x
            if valid:
                for k,v in w.items(): z=(z & ~(1<<k)) | (v<<k)
            require((valid,z)==F[x][e],'oracle disagreement',x,e,z)

def projection(m):
    table={}
    for x in X:
        sig=(Y[x],tuple((ok,z&m) for ok,z in F[x]))
        if table.setdefault(x&m,sig)!=sig: return False
    return True

def distinguish():
    # A pair is marked in round d iff first distinguished within d commands.
    pairs=list(combinations(X,2))
    seen={(x,z) for x,z in pairs if Y[x]!=Y[z]}
    counts=[len(seen)]
    while True:
        more=set()
        for x,z in pairs:
            if (x,z) in seen: continue
            for (a,i),(b,j) in zip(F[x],F[z]):
                if a!=b or (min(i,j),max(i,j)) in seen:
                    more.add((x,z))
                    break
        if not more: return pairs,seen,counts
        counts.append(len(more))
        seen.update(more)

def validate(t):
    if 'T' in t: t=t['T']
    require(t['y']==Y,'output')
    deriv=[[int(Y[x]!=Y[x^(1<<i)]) for x in X] for i in range(N)]
    require(t['derivatives']==deriv,'derivatives')
    support=[i for i,d in enumerate(deriv) if any(d)]
    require(sorted(t['support'])==support,'support')
    stable=[m for m in X if projection(m)]
    least=min(stable,key=int.bit_count)
    require(all(m&least==least for m in stable),'no least stable mask')
    closure=[i for i in range(N) if least>>i&1]
    require(sorted(t['closure'])==closure,'closure')
    c=t['classes']
    require(len(c)==len(X) and set(c)==set(range(len(t['decode']))),'classes')
    pairs,seen,counts=distinguish()
    for x,z in pairs: require((c[x]!=c[z])==((x,z) in seen),'minimality',x,z)
    misses=holds=hidden=reject=0
    for x in X:
        k=c[x]
        require(t['decode'][k]==Y[x],'decode',x)
        for e,(valid,z) in enumerate(F[x]):
            same=Y[x]==Y[z]
            reject+=not valid
            holds+=same
            hidden+=same and k!=c[z]
            require(t['enabled'][k][e]==valid,'status',x,e)
            require(t['update'][k][e]==c[z],'class transition',x,e)
            require(t['guard'][k][e]==same==t['exact'][x][e],'equality',x,e)
            cheap=t['cheap'][x][e]
            require(cheap in (0,1) and (same or not cheap),'cheap unsound',x,e)
            misses+=same and not cheap
    print('T support',support,'closure',closure,'stable masks',stable,'classes',len(set(c)))
    print('pair counts by shortest distinguishing length',counts,'indistinguishable',len(pairs)-len(seen))
    print('edges',len(X)*len(E),'rejected',reject,'holds',holds,'silent class changes',hidden,'cheap misses',misses)

def check_alloc(allocation):
    require(bool(allocation),'empty allocations')
    costs=[]
    for name,a in allocation.items():
        s,dec,roots=a['s'],a['decode'],a['roots']
        require(len(s)==len(X) and set(s)==set(range(len(dec))) and len(dec)==len(roots),'labels',name)
        require(len(dec)<=4,'budget',name)
        reads=writes=0
        for x in X:
            k=s[x]
            require(dec[k]==Y[x],'allocation decode',name,x)
            for e,(valid,z) in enumerate(F[x]):
                if not valid: continue
                node=roots[k][e]
                while isinstance(node,list):
                    i,l,r=node
                    require(type(i)==int and 0<=i<N,'test',name,i)
                    reads+=1
                    node=r if z>>i&1 else l
                require(type(node)==int and node==s[z],'repair',name,x,e,z)
                writes+=k!=s[z]
        require((reads,writes)==(a['reads'],a['writes']),'accounting',name,reads,writes)
        costs.append((reads,writes))
    print('candidates',len(costs),'read range',min(r for r,w in costs),max(r for r,w in costs),
          'write range',min(w for r,w in costs),max(w for r,w in costs))

if __name__=='__main__':
    check_case()
    print('PASS circuit and scalar oracle',len(X),'states',len(X)*len(E),'edges')
    if len(sys.argv)>1:
        for filename,check in zip(sys.argv[1:],(validate,check_alloc)):
            data=Path(filename).read_bytes()
            print(filename,sha256(data).hexdigest())
            check(json.loads(data))
            print('PASS',filename)
