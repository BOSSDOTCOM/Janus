"""Early shrinkage fitting. No packages outside the inherited lab."""
from features import *
def examples():
 z=[]
 for i,t in enumerate(data('train.json')['records_selected']):
    b=board(t['moves'])
    lab=data(f'labels/{i}.json')
    rows=[]
    for m,y in lab['choices'].items():
        x=b.parse_uci(m)
        if b.is_capture(x) or x.promotion or b.is_check():continue
        a=b.copy();a.push(x)
        rows.append((both(a,b.turn),y['cp'],m))
    for (p,u,m),(q,v,n) in itertools.combinations(rows,2):
        z.append(dict(i=i,a=m,b=n,left=p,right=q,gap=max(-125,min(125,u-v))))
 return z
def vector(t,terms):
 def calc(pair):
    a,b=[r+[r[i]*r[j] for i,j in terms] for r in pair]
    return [x-y for x,y in zip(a,b)]
 return [x-y for x,y in zip(calc(t['left']),calc(t['right']))]
# integer coefficient grid, Gaussian pull to conventional values
def fit(z,prior,scale,terms):
 x=[vector(t,terms) for t in z]
 w=prior[:]; err=[t['gap']-sum(a*b for a,b in zip(r,w)) for t,r in zip(z,x)]
 for _ in range(10):
    for j,radius in enumerate(scale):
        if not radius:continue
        lam=45**2/radius**2
        col=[r[j] for r in x]
        dx=round((sum(e*a for e,a in zip(err,col))+lam*(prior[j]-w[j]))/(lam+sum(a*a for a in col)))
        delta=max(prior[j]-2*radius,min(prior[j]+2*radius,w[j]+dx))-w[j]
        w[j]+=delta
        err=[e-a*delta for e,a in zip(err,col)]
 return dict(w=w,terms=terms,sse=sum(e*e for e in err),n=len(z))
if __name__=='__main__':
 z=examples()
 write('pairs.json',z)
 prior=[1,2,3,5,12,3,28,17,-13,-10,4,14,-4,-12,-6,-1,-9,0]
 scale=[0,1,2,2,6,2,0,7,5,5,2,6,3,6,4,1,5,0]
 models={'B':dict(w=[1,1,8,4]+[0]*14,terms=[]),'C':fit(z,[1,1,4,5]+[0]*14,[0,2,4,4]+[0]*14,[]),'D':fit(z,prior,scale,[])}
 e=prior[:];e[13:17]=[8,1,0,-5]
 models['E']=fit(z,e+[-7,-3,-1,-4],scale+[2,1,1,2],[[13,17],[14,17],[15,17],[14,16]])
 sys.path.insert(0,str(base/'axiom'))
 from interactions import synth
 models['F'],log=synth(z,prior,scale,fit,vector)
 write('discovery.json',log)
 write('models.json',models)
 print(models)
 lines=['// Derived by fit.py']
 for k,m in models.items():
    lines.append('if(id=='+str(7+'BCDEF'.index(k))+')return '+'+'.join(str(w)+'*'+('x['+str(j)+']' if j<18 else 'x[%d]*x[%d]'%tuple(m['terms'][j-18])) for j,w in enumerate(m['w']) if w)+';')
 write('native.json',lines)
 (home/'weights.inc').write_bytes(('\n'.join(lines)+'\n').encode())
