"""Train four integer evaluators. Screening sees no analyst labels."""
from measure import *
def lane(task,i):
 pin(2*i+2)
 source=sample('pilot' if task=='dev' else 'train')
 with ExitStack() as s:
    c=clients(s,['H'])['H']
    if task!='screen':e=s.enter_context(teacher())
    if task=='dev':ids=range(i,80,5)
    elif task=='screen':ids=range(i,len(source),5)
    else:
        z=read('training/selection.json')
        ids=(z['R']+z['T'])[i::5]
    for k in ids:
        f=f'{task}/{k:04}.json'
        if (here/f).exists():continue
        p=source[k]['moves']
        t=time.perf_counter();b=board(p)
        if task!='label':
            z=example(c,p)
            z.update(game=source[k]['game'],seconds=time.perf_counter()-t)
            if task=='screen':put(f,z);continue
        else:z=read(f'screen/{k:04}.json')
        if 'moves' in z:
            t=time.perf_counter()
            z['early']={m:assess(e,b,m,12000) for m in z['moves']}
            z['teacher']={m:assess(e,b,m,60000) for m in z['moves']}
            z['labelSeconds']=time.perf_counter()-t
            z['free3']=query(c,p,'depth 3')
            z['free4']=query(c,p,'depth 4')
        put(f,z)
def leverage(x):
 return math.sqrt(sum((v*w)**2 for v,w in zip(x,radius)))
def priority(z):return leverage(z['B'])/(5+z['gap'])
def eligible(z):return z.get('quiet',False) and z['gap']<=150
def select():
 rows=[read(f'screen/{j:04}.json') for j in range(5000)]
 excluded=set(read('check/prefix.json')['blocked'])
 ok=[k for k,z in enumerate(rows) if k not in excluded and eligible(z)]
 assert len(ok)>=2500,len(ok)
 R=ok[:1000]
 pool=ok[1000:2500]
 T=sorted(pool,key=lambda k:(-priority(rows[k]),k))[:1000]
 put('training/selection.json',dict(R=R,T=T,eligible=ok,pool=pool))
 print('eligible',len(ok),'last',R[-1],pool[-1])
def tg(z):
 a,b=z['moves'];v=z['teacher']
 return v[a]['cp']-v[b]['cp']
def train(rows,mode,flip=False):
 # Fixed direct pair fit. B switches input Jacobian only.
 X=[];y=[]
 for t in rows:
    g=tg(t)
    a,b=t['moves']
    if abs(g)<12 or g*(t['early'][a]['cp']-t['early'][b]['cp'])<=0:continue
    X.append(t[mode]);y.append(max(-125,min(125,g))*(-1 if flip else 1))
 w=prior[:]
 err=[v-dot(w,x) for v,x in zip(y,X)]
 def loss():
    return sum(e*e for e in err)+sum((45*(v-a)/r)**2 for v,a,r in zip(w,prior,radius) if r)
 losses=[loss()]
 for _ in range(10):
    for j,r in enumerate(radius):
        if not r:continue
        lam=(45/r)**2
        col=[x[j] for x in X]
        delta=round((sum(v*e for v,e in zip(col,err))+lam*(prior[j]-w[j]))/(sum(v*v for v in col)+lam))
        delta=max(prior[j]-2*r,min(prior[j]+2*r,w[j]+delta))-w[j]
        w[j]+=delta
        err=[e-a*delta for a,e in zip(col,err)]
    losses.append(loss())
 return dict(w=w,used=len(y),objective=losses)
def datafit():
 sel=read('training/selection.json')
 models={'Parent':prior};log={}
 for col in ['R','T']:
    rows=[read(f'label/{k:04}.json') for k in sel[col]]
    print(col,len(rows),'labels',sum(v['n'] for t in rows for v in t['teacher'].values()),'seconds',sum(t['labelSeconds'] for t in rows))
    for m in ('F','B'):
        for split,sub in [('',rows),('a',rows[::2]),('b',rows[1::2])]:
            name=m+col+split
            result=log[name]=train(sub,m)
            models[name]=result['w']
        if col=='T' and m=='B':
            log['Flip']=train(rows,m,True)
            models['Flip']=log['Flip']['w']
 print('full weights',{m:w for m,w in models.items() if not m.endswith(('a','b'))})
 put('training/fit.json',log);put('weights.json',models)
if __name__=='__main__':
 if sys.argv[1]=='lane':lane(sys.argv[2],int(sys.argv[3]))
 else:
    for a in sys.argv[1:]:
        if a=='select':select()
        elif a=='fit':datafit()
        else:parallel([__file__,'lane',a])
