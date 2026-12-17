"""Three actions and two defensive replies with an intentionally shared leaf."""
from itertools import product
import json
from pathlib import Path
def sat(x):return max(-2,min(2,x))
# Last leaf is the first one again. One variable must affect both occurrences.
def backup(w,x):
 a,b,c,d,e=x
 l=[a+w,b-w,c-w,d+w,e+2*w,a+w]
 u=list(map(sat,l))
 v=[min(u[i:i+2]) for i in range(0,6,2)]
 return v,[j for j,t in enumerate(v) if t==max(v)],l
def independent(w,x):
 # Negamax from the opponent's perspective. Enumerate all maximizing replies.
 g=[((0,1),(1,-1)),((2,-1),(3,1)),((4,2),(0,1))]
 return [-max(sorted([-2,-x[i]-k*w,2])[1] for i,k in edges) for edges in g]
def proof():
 counts=dict(total=0,strict=0,reversal=0,reply=0,third=0,tie=0,clip=0,horizon=0,correct=0)
 eg={}
 for x in product(range(-2,3),repeat=5):
    v,b,l=backup(0,x)
    pick=b[0];active=[2*j+(l[2*j+1]<l[2*j]) for j in range(3)]
    for w in [-2,-1,1,2]:
        counts['total']+=1
        y,opt,raw=backup(w,x)
        assert independent(w,x)==y
        # A horizon that ends before the opponent moves uses the first endpoint.
        early=[sat(raw[i]) for i in (0,2,4)]
        forecast=[sat(raw[i]) for i in active]
        k=forecast.index(max(forecast))
        for key,test in dict(strict=len(opt)==1,correct=k in opt,third=k!=pick and opt[0] not in (pick,k),
           reply=forecast!=y,tie=len(opt)>1 or len(b)>1,clip=any(abs(t)>2 for t in raw),
           reversal=k!=pick and forecast[k]>forecast[pick] and y[k]<y[pick],horizon=early.index(max(early)) not in opt).items():
            if test:
                counts[key]+=1
                if key not in eg:eg[key]=dict(x=x,w=w,before=v,forecast=forecast,after=y,optimal=opt)
 assert min(counts.values())>0
 # A fixed incumbent leaf cannot certify the smallest live intervention.
 return dict(counts=counts,examples=eg)
if __name__=='__main__':
 p=Path(__file__).with_name('toy.json');raw=json.dumps(proof(),indent=1).encode()
 if p.exists():assert p.read_bytes()==raw
 else:p.write_bytes(raw)
 print(proof()['counts'])
