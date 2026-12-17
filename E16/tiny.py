from common16 import *
# Child indexes in four-leaf subtrees. -1 denotes a fixed terminal.
links=[(0,1,2,3),(2,4,1,0),(3,-1,4,2)]
slopes=[1,-1,2,-2,1]
def replay(x,w,j):
 u=[(3*x[0],None) if i<0 else (x[i]+w*slopes[i],slopes[i]) for i in links[j]]
 clipped=[(max(-2,min(2,v)),i,None if abs(v)>=2 else d) if d!=None else (v,i,None) for i,(v,d) in enumerate(u)]
 best=[max(clipped[i:i+2],key=lambda y:y[0]) for i in (0,2)]
 return min(best,key=lambda y:y[0])
def ref(x,w,j):
 y=[sorted([-2,t+d*w,2])[1] for t,d in zip(x,slopes)]+[3*x[0]]
 # Negamax using signs and stable first choice.
 a,b,c,d=[[0,1,2,3],[2,4,1,0],[3,5,4,2]][j]
 r=min(-y[a],-y[b]);s=min(-y[c],-y[d])
 k=(0 if y[a]>=y[b] else 1) if r>=s else (2 if y[c]>=y[d] else 3)
 return -max(r,s),k
def runall():
 stats=Counter();witness={}
 for x in itertools.product(range(-1,2),repeat=5):
    old=[replay(x,0,j) for j in range(3)]
    for w in [-2,-1,0,1,2]:
        a=[replay(x,w,j) for j in range(3)]
        assert [v[:2] for v in a]==[ref(x,w,j) for j in range(3)]
        assert w or a==old
        m=max(z[0] for z in a)
        def hit(k,q):
            if q:stats[k]+=1;witness.setdefault(k,[x,w,old,a])
        hit('trees',True);hit('third',m>max(a[0][0],a[1][0]));hit('tie',sum(z[0]==m for z in a)>1)
        hit('reply',any(i[1]//2!=j[1]//2 for i,j in zip(old,a)))
        hit('later',any(i[1]//2==j[1]//2 and i[1]!=j[1] for i,j in zip(old,a)))
        hit('clipped',any(z[2]==None and abs(z[0])==2 for z in a))
        hit('terminal',a[2][1]==1 and a[2][2] is None)
        hit('transposed',any(links[j][z[1]]==links[k][a[k][1]] for j,z in enumerate(a) for k in range(j)))
        hit('wrong',all(q[2]!=None for q in old[:2]) and (old[0][0]-old[1][0]+w*(old[0][2]-old[1][2]))*(a[0][0]-a[1][0])<0)
 assert len(stats)==9
 save('tiny.json',dict(count=stats,examples=witness));print(stats)
if __name__=='__main__':runall()
