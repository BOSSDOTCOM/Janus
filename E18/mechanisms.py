"""Off-budget explanatory controls only. All choices depend solely on paid training rows."""
from train import *
def refit(X,normalize=False,limit=10):
 # Quadratic sufficient statistics, exact integer step with round-even.
 w=prior[:];cols=list(zip(*[x+[-y] for x,y in X]))
 gram=[[sum(i*j for i,j in zip(a,b)) for a in cols] for b in cols]
 seen={};history=[]
 for sweep in range(limit):
    if tuple(w) in seen:break
    seen[tuple(w)]=sweep;history.append(w[:])
    for j,r in enumerate(radius):
        if r:
            bias=2025*(len(X) if normalize else 1)
            scale=r*r*(500 if normalize else 1)
            num=bias*(prior[j]-w[j])-dot(w+[1],gram[j])*scale
            den=bias+gram[j][j]*scale
            t,u=divmod(abs(num),den)
            t+=2*u>den or (2*u==den and t%2==1)
            w[j]=max(prior[j]-2*r,min(prior[j]+2*r,w[j]+(t if num>=0 else -t)))
 return w,dict(rounds=len(history),cycle=len(history)-seen.get(tuple(w),len(history)))
def variants(corpus):
 weights={};info={}
 def add(name,rows,kind='target',norm=False,sweeps=10):
    v=[(r['r']['B'],r[kind]) for r in rows]
    w,z=refit(v,norm,sweeps)
    weights[name]=w
    info[name]=z|dict(ids=[r['i'] for r in rows],families=len({tuple(r['r']['path'][:2]) for r in rows}),patterns=len({tuple(x) for x,_ in v}),
        absGap=st.mean(abs(y) for _,y in v),error=st.mean(abs(y-dot(x,w)) for x,y in v))
 for k,(rows,fs) in corpus.items():
    for f in fs[2:]:
        name=k+str(f['deadline']//1000)
        x=[z for z in rows[:f['n']] if z.get('ok')]
        assert refit([(z['r']['B'],z['target']) for z in x])[0]==f['w']
        add(name+'Reg',x,norm=True)
        add(name+'Limit',x,sweeps=200)
        add(name+'Joint',x,norm=True,sweeps=200)
 # Cross-target and gate controls on same paid rows. Match target magnitude restrictions at deep only.
 s=[z for z in corpus['Stable'][0] if z['hi'] and not mate(z['hi']) and not mate(z['lo']) and abs(gap(z['hi']))>=12]
 for z in s:z['cheap']=cap(gap(z['lo']))
 same=[z for z in s if z['ok']]
 rng=random.Random(180027)
 for tag,X in [('Agree',same),('Ungated',s),('Equal',rng.sample(s,len(same)))]:
    for kind in ['cheap','target']:add(tag+kind,X,kind)
 # Composition matched within phase, material imbalance, teacher budget and absolute label band.
 X=[z for z in corpus['Shallow'][0] if z.get('ok')]
 bins=defaultdict(list);rng.shuffle(X)
 def family(z):return tuple(z['r']['path'][:2])
 for z in X:
    p=z['r']['path'];b=board(p)
    material=sum((len(b.pieces(i,True))-len(b.pieces(i,False)))*w for i,w in enumerate([0,1,3,3,5,9]) if i)
    bins[len(p)//14,material,abs(z['target'])//30].append(z)
 sets=defaultdict(list)
 for v in bins.values():
    n=len(v)//8
    if not n:continue
    counts=Counter(family(z) for z in v)
    seen=Counter()
    def order(z):
        fam=family(z);seen[fam]+=1;return seen[fam]
    sets['Narrow']+=sorted(v,key=lambda z:-counts[family(z)])[:n]
    sets['Diverse']+=sorted(v,key=order)[:n]
    sets['Uniform']+=v[:n];sets['Double']+=v[:2*n];sets['Quad']+=v[:4*n]
 for k,rows in sets.items():add(k,rows,norm=True)
 return weights,info
