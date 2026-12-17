from probe18 import *
from infer import *
def cross(mat):
 # Independent fits crossed with independent common roots. Two-way additive variance
 # envelope counts the interaction twice. Also give root-only and fit-only intervals.
 means=list(map(mean,mat));roots=list(map(mean,zip(*mat)))
 n=len(means);m=len(roots);mu=mean(means)
 u=1.96*stats.stdev(roots)/m**.5
 ci=tfit(means)
 half=math.hypot(ci[2]-mu,u*({16:2.13145,4:3.18245}[n]/1.96))
 omit=[(mu*m-z)/(m-1) for z in roots]
 return dict(ci=[mu,mu-half,mu+half],root=[mu-u,mu+u],fit=ci[1:],fitMeans=means,omit=[min(omit),max(omit)],influence=sorted(range(m),key=lambda i:-abs(mu-roots[i]))[:4])
def evaluate(a,n):
 s=rd('selection.json');idx=rd('map.json');b=book18(a)
 obs=[(r,len(z['moves']),i) for i,(r,z) in enumerate(zip(obs18(a),b)) if str(n) in r['labels']]
 main=['H']+list(rd('models.json'))
 vals={m:[regret(r,m,20,n) for r,_,i in obs] for m in main}
 choices={m:[pos(r,m,20) for r,_,i in obs] for m in main}
 phases=[min(2,p//22) for _,p,i in obs]
 out={}
 for name in ['all','long']:
    group=s['fits' if name=='all' else 'long']
    labels=['H']+list(set.intersection(*(set(idx[g]) for g in group)))
    labels.sort()
    def get(k,g):return idx[g].get(k,k)
    def mat(k):return [vals[get(k,g)] for g in group]
    def at(k):return [v for row in mat(k) for v in row]
    def change(k,t):
        d=[[u-v for u,v in zip(z,y)] for z,y in zip(mat(k),mat(t))]
        disagree=mean(int(a!=b) for g in group for a,b in zip(choices[get(k,g)],choices[get(t,g)]))
        x,y=at(k),at(t)
        return cross(d)|dict(different=disagree,new=mean(int(v>=100>u) for u,v in zip(x,y)),rescue=mean(int(u>=100>v) for u,v in zip(x,y)))
    level={};diff={}
    for k in labels:
        x=at(k);m=len(x)
        level[k]=cross(mat(k))|dict(median=stats.median(x),severe=sum(z>=100 for z in x)/m,agree=x.count(0)/m,
             tail=mean(sorted(x)[-math.ceil(.1*m):]),phase=[mean(y for y,p in zip(x,phases*len(group)) if p==j) for j in range(3)])
        if k!='H':diff['H-'+k]=change('H',k)
    todo=[('Stable60','Shallow60')]
    for k in ['Shallow','Stable','Deep']:
        todo.extend((k+str(i),k+str(j)) for i,j in [(15,30),(30,60),(60,300),(300,900),(60,900)])
        for d in ['60','300','900']:
            todo.extend([(k+d,k+d+t) for t in ['Reg','Limit','Joint']])
            if k!='Shallow':todo.append((k+d,'Shallow'+d))
    todo.extend([('Uniform','Diverse'),('Narrow','Diverse'),('Uniform','Double'),('Double','Quad')])
    for g in ['Agree','Equal','Ungated']:
        todo.append((g+'cheap',g+'target'))
        for u in ['cheap','target']:todo.append((g+u,'Agree'+u))
    for t,k in todo:
        if {t,k}<=set(labels) and t!=k:diff[t+'-'+k]=change(t,k)
    out[name]=dict(level=level,difference=diff)
 write18(f'results/{a}{n}.json',out)
if __name__=='__main__':
 for a in ['test','repeat']:
    for n in [60000,180000]:evaluate(a,n)
