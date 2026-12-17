"""Outside play. Advice clocks are priced in full, including its own D-1 iteration."""
import cross20 as x
from evidence20 import *
H,N=x.ADVICE
HINT=['none',H,N]
def unpack(a,slot):
 for q in x.blocks.read(x.sets(a,slot)):
    i=q['i'];f=q['fit']
    for z in q['arms']:
        d=z['d'];r=dict(a=a,i=i,fit=f,d=d,arms={},again=len(z['cost'])>len(z['final']),advised={})
        r['suggested']={k:t[0]['pv'][0] for k,t in z['advice'].items()}
        r['same']=r['suggested'][H]==r['suggested'][N]
        r['advised']={k:dict(ns=[p['ns'] for p in v],n=v[0]['n'],score=v[0]['score'],pv=v[0]['pv']) for k,v in z['advice'].items()}
        for who in x.ADVICE:
            head=r['arms'][who]={}
            for hint in HINT:
                tag=who+'-'+hint
                t=z['final'][tag];q0=z['forced'][who];m=t['first']
                elapsed=[y for k,y in z['cost'] if k==tag]
                cost=[0]*len(elapsed) if hint=='none' else r['advised'][hint]['ns']
                assert len(cost)==len(elapsed)==1+int(r['again'])
                gap=t['score']-q0[m][0];assert gap>=0
                head[hint]=dict(t,correct=gap==0,gap=gap,trial=elapsed,ns=mean(elapsed),prior=mean(cost),paid=mean(elapsed)+mean(cost))
            assert len({c['score'] for c in head.values()})==1
            if r['same']:
                assert all(head[N][t]==head[H][t] for t in z['final'][who+'-'+N])
        yield r
def key(r):return r['a'],r['i']
def matrix(seq):
 # First field is the cost relative to the ordinary no-advice game with this final value.
 return dict(arms=len(seq),correct=mean(q['correct'] for q in seq),gap=mean(min(300,q['gap']) for q in seq),ties=sum(q['correct'] and q['first']!=q['pv'][0] for q in seq),
     mean={k:mean(z[k] for z in seq) for k in ('n','evals','stand','retries','hits','scouts','changes','tactical','ns','prior','paid','cut','qc')})
def compare(series,who,a,b,full=True):
 z=[]
 for r in series:
    y=r['arms'][who]
    z.append([key(r),r['fit'],y[a],y[b]])
 if not z:return dict(n=0)
 def ratios(col):return ratio([(k,f,i[col],j[col]) for k,f,i,j in z])
 measures={k:ratios(k) for k in ['n','ns','paid']}
 measures['nPairs']=len(z)
 measures['accuracy']=uncertainty((k,f,int(i['correct'])-int(j['correct'])) for k,f,i,j in z)
 measures['dPV']=sum(i['pv']!=j['pv'] for _,_,i,j in z)
 measures['choiceDiff']=sum(i['pv'][0]!=j['pv'][0] for _,_,i,j in z)
 measures['paidReversals']=sum((i['ns']-j['ns'])*(i['paid']-j['paid'])<0 for _,_,i,j in z)
 if not full:return measures
 g=groups(z,lambda v:v[1]);per={}
 for f,rows in g.items():
    saved={col:1-sum(i[col] for _,_,i,j in rows)/sum(j[col] for _,_,i,j in rows) for col in ['n','ns','paid']}
    per[f]=saved
 dual=[q for q in z if len(q[2]['trial'])==2]
 detail={}
 if dual:
    detail={t:ratio([(k,f,i['trial'][l],j['trial'][l]) for k,f,i,j in dual]) for l,t in enumerate(['first','reverse'])}
    detail['agreement']=sum((i['trial'][0]-j['trial'][0])*(i['trial'][1]-j['trial'][1])>0 for k,f,i,j in dual)
    detail['n']=len(dual)
    detail['both']=ratio([(k,f,i['ns'],j['ns']) for k,f,i,j in dual])
 steps=sorted([(j['n']-i['n'],k,f,j['ns']-i['ns'],j['paid']-i['paid']) for k,f,i,j in z])
 changes=defaultdict(list)
 for k,f,i,j in z:
    name=('+' if i['correct'] else '-')+('+' if j['correct'] else '-')
    changes[name].append([k,f,i,j])
 counts={name:dict(count=len(t),n=ratio([(k,f,i['n'],j['n']) for k,f,i,j in t]),ns=ratio([(k,f,i['ns'],j['ns']) for k,f,i,j in t])) for name,t in changes.items() if len(t)>0 and (len({k for k,f,i,j in t})*len({f for k,f,i,j in t})==len(t))}
 measures.update(accuracyPaired=Counter(('+' if i['correct'] else '-')+('+' if j['correct'] else '-') for k,f,i,j in z),pairedPrices=counts,repeat=detail,fitSavings=per,low=steps[:5],high=steps[-5:][::-1])
 return measures
def aggregate(rows):
 if not rows:return dict(n=0)
 r={'n':len(rows),'suggestionsAgree':sum(q['same'] for q in rows)}
 for k in x.ADVICE:
    cond=lambda q:[c for c in rows if c['same']==q]
    d=r[k]={'hints':{h:matrix([v['arms'][k][h] for v in rows]) for h in HINT},
            'compare':compare(rows,k,N,H),'Nfree':compare(rows,k,N,'none',False),'Hfree':compare(rows,k,H,'none',False)}
    # Same-advice partitions are fit-dependent, so report pooled timings without pseudo-cluster intervals.
    for flag in [False,True]:
        use=cond(flag)
        if not use:continue
        q=d['identical' if flag else 'different']=dict(rows=len(use))
        for col in ['n','ns','paid']:
            q[col]=1-sum(v['arms'][k][N][col] for v in use)/sum(v['arms'][k][H][col] for v in use)
        q['times']=dist(1-v['arms'][k][N]['ns']/v['arms'][k][H]['ns'] for v in use)
        if flag:assert q['n']==0
 return r
def program(dev):
 rows=[]
 for a in (['choice'] if dev else x.CROSS):
    for s in (range(len(x.FITS)) if a in x.ORD else [0]):
        rows.extend(unpack(a,s))
 return rows
def evaluate(dev=False):
 pin(0);guard(dev)
 rows=program(dev);summary={}
 for name,z in sets(dev,rows).items():
    lead='pilot0' if dev else x.DEMO
    out=summary[name]={}
    out['pooledD4']=aggregate([v for v in z if v['d']==4])
    for d in range(3,6):out[str(d)]=aggregate([v for v in z if v['fit']==lead and v['d']==d])
    print(name,'cases',out['pooledD4']['n'],'H final',out['4']['H']['compare']['ns']['mean'],flush=True)
 publish('advice.json',summary,dev)
if __name__=='__main__':evaluate('trial' in sys.argv)
