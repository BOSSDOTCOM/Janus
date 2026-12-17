"""No game results, labels or files available through the policy API."""
import math,hashlib
arms=['Shallow','Deep','Stable','Random','Margin','Conflict','Axiom']
def gap(v):return v[0]['cp']-v[1]['cp']
def cap(x):return max(-125,min(125,x))
def mate(v):return any(q['mate'] is not None for q in v)
def target(k,cheap,deep):
 v=deep or cheap
 y=gap(v)
 use=not mate(v) and abs(y)>=12
 if k=='Stable':use=use and not mate(cheap) and y*gap(cheap)>0
 return use,cap(y)
def correction(c,d):return int(mate(c)!=mate(d) or abs(cap(gap(c))-cap(gap(d)))>=35 or gap(c)*gap(d)<0 and abs(gap(d))>=12)
def dot(a,b):return sum(i*j for i,j in zip(a,b))
def signals(b,c,h,scale):
 # b is signed mover's searched difference. scale supplied by inherited box.
 g=gap(c);t=cap(g)
 risk=math.sqrt(sum((x*d)**2 for x,d in zip(b,scale)))
 j,k=[q['d'] for q in c]
 return [1,min(abs(g),500)/125,abs(t)/125,int(abs(g)<12),int(abs(g)>125),int(mate(c)),min(500,abs(c[0]['cp'])+abs(c[1]['cp']))/500,
         (j+k-24)/8,abs(j-k)/4,(len(c[0]['pv'])+len(c[1]['pv']))/16,
         h/100,abs(h-t)/125,int(h*g<0),min(risk/70,4),min(abs(h-t),200)*min(risk,140)/10000,abs(b[0])/300]
def evaluate(x,m):
 raw=lambda k:dot(x,m[k])
 return [min(.995,max(.005,raw('reliability'))),raw('gain'),max(50,raw('price'))]
def rank(k,x,m,key):
 p,u,ms=evaluate(x,m)
 if k=='Margin':return -x[2]
 if k=='Conflict':return x[11]+.3*x[12]
 if k=='Random':return int(hashlib.sha256(('1729'+key).encode()).hexdigest()[:12],16)/2**48
 if k=='Ridge':return p
 if k=='NoConflict':return min(1,max(0,dot(x[:10],m['short'])))
 if k=='NoValue':return 100*p/ms
 return (p+.12*max(-1,min(u,2)))*(1 if k=='NoPrice' else 100/ms)
def action(k,r,c,m):
 if k=='Stable':return True,None
 if k=='Shallow':return False,None
 assert k!='Deep'
 x=signals(r['B'],c,r['gap'],m['scale'])
 score=rank(k,x,m,r['game'])
 return score>=m['cut'][k],[x,score,evaluate(x,m)]
