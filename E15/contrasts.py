"""Aggregate repeated observations at roots. No independent-move inference."""
from core15 import *
from collections import Counter
def obs(arm):
 q=sorted((here/'scan'/arm).glob('*.json'))
 assert q and [int(p.stem) for p in q]==list(range(len(q)))
 return [json.load(open(p)) for p in q]
def value(r,move,n=60000):return r['labels'][str(n)]['forced'][move]['cp']
def loss(r,move,n=60000):
 z=r['labels'][str(n)]['forced']
 return min(300,max(v['cp'] for v in z.values())-z[move]['cp'])
def pos(r,m,k):return r['q'][m][str(k)]['move']
def regret(r,m,k,n=60000):return loss(r,pos(r,m,k),n)
def estimate(x,z=1.96):
 mu=st.mean(x);sd=st.stdev(x);d=z*sd/math.sqrt(len(x))
 return [mu,mu-d,mu+d,sd]
def bootstrap(x):
 rng=random.Random(157)
 bs=sorted(sum(rng.choices(x,k=len(x)))/len(x) for _ in range(5000))
 return [bs[124],bs[-125]]
def win(x):
 if x>=25:return 1
 if x<=-25:return -1
 return 0
def classify(r):
 h,k,u,v=[pos(r,m,d) for d in [4,5] for m in 'HK']
 a,b,c,d=[loss(r,m) for m in [h,k,u,v]]
 initial=b-a;end=d-c
 raw=[value(r,m) for m in (h,k,u,v)]
 early=[loss(r,m,15000) for m in (h,k,u,v)]
 select=win(early[1]-early[0]);confirm=win(initial)
 both='both improve' if a-c>=15 and b-d>=15 else 'both worse' if c-a>=15 and d-b>=15 else 'mixed or stable'
 # Multi-label events, all use the same complete root denominator.
 tags=dict(disagree=h!=k,initial=initial>=25,negative=initial<=-25,close=h!=k and abs(initial)<25,
    highReversal=(raw[0]-raw[1])*(early[1]-early[0])<0,
    persists=initial>=25 and end>=25,stillHurts=initial<=-25 and end<=-25,
    reverses=win(initial)*win(end)<0,newErrorK=d-b>=25,newErrorH=c-a>=25,
    recovers=initial>=25 and a<=15 and d<=15 and b-d>=25,
    reverseRecovers=initial<=-25 and b<=15 and c<=15 and a-c>=25,
    findsMove=initial>=25 and v==h,comparable=initial>=25 and v!=h and abs(a-d)<=15 and b-d>=15,
    fades=initial>=25 and k==v and c-a>=25,
    lowSelect=select==1,retains=select==1 and confirm==1,screenCatch=select==1 and confirm==1 and a<=15 and d<=15 and b-d>=25,
    stronger=initial>=25 and end-initial>=25,bothImprove=both=='both improve',bothWorse=both=='both worse')
 return dict(moves=[h,k,u,v],loss=[a,b,c,d],early=early,raw=raw,delta=initial-end,initial=initial,end=end,tags=[z for z,x in tags.items() if x])
def bymode(rows,ms,modes):
 d={}
 for m in ms:
    d[m]={}
    for key in modes:
        ks=[key,key+'2'] if key in ('lo','hi') else [key]
        trials=[r['q'][m][k] for r in rows for k in ks]
        l=[st.mean(regret(r,m,k) for k in ks) for r in rows]
        v=[regret(r,m,ks[0]) for r in rows]
        d[m][key]=dict(loss=estimate(l),median=st.median(l),top10=st.mean(sorted(l)[-math.ceil(len(l)/10):]),severe=sum(x>=100 for x in v),
             ms=st.mean(t['wall'] for t in trials),depth=st.mean(t['iters'][-1]['d'] for t in trials),reported=st.mean(t['iters'][-1]['n'] for t in trials),
             total=sum(t.get('total',0) for t in trials),unfinished=sum(t.get('total',0)-t.get('completed',0) for t in trials),
             agree=sum(pos(r,m,ks[0])==r['labels']['60000']['free']['pv'][0] for r in rows),
             repeat=sum(pos(r,m,ks[0])!=pos(r,m,ks[-1]) for r in rows))
 return d
def timechange(rows,m):
 cols=[]
 for r in rows:
    for suffix in ['','2']:
        x,y=[r['q'][m][k+suffix] for k in ['lo','hi']]
        deeper=y['iters'][-1]['d']>x['iters'][-1]['d']
        change=y['move']!=x['move']
        d=loss(r,x['move'])-loss(r,y['move'])
        cols.append([deeper,change,change and deeper,d>=25,d<=-25])
 return [sum(v) for v in zip(*cols)]
def analyze(arm):
 rows=obs(arm)
 paths=list(map(classify,rows))
 x=[p['delta'] for p in paths]
 ix=sorted(range(len(x)),key=lambda i:-abs(x[i]))
 low=[p['early'][1]-p['early'][0]-p['early'][3]+p['early'][2] for p in paths]
 def u(t):return math.tanh(t/200)
 alt=[u(a)-u(b)-u(c)+u(d) for a,b,c,d in (p['raw'] for p in paths)]
 contrast={}
 for a,b in ['HK','HC','KC']:
    v={}
    for k in ['3','4','5','6','lo','hi','n']:
        ks=[k,k+'2'] if k in ['lo','hi'] else [k]
        v[k]=[st.mean(regret(r,b,j)-regret(r,a,j) for j in ks) for r in rows]
    contrast[a+b]={k:estimate(val) for k,val in v.items()}
    for i,j in ['34','45','56','35','46','36']:
        contrast[a+b][i+j]=estimate([t-s for t,s in zip(v[i],v[j])])
    contrast[a+b]['time']=estimate([t-s for t,s in zip(v['lo'],v['hi'])])
 def component(m):return estimate([regret(r,m,4)-regret(r,m,5) for r in rows])
 sub={}
 for i in range(3,6):
    diff=[regret(r,'H',i)-regret(r,'K',i+1) for r in rows]
    cost=[r['q']['K'][str(i+1)]['wall']-r['q']['H'][str(i)]['wall'] for r in rows]
    sub[str(i)]=dict(excess=estimate(diff,2.242),saving=estimate(cost,2.242))
 pair=[int('recovers' in p['tags'])-int('reverseRecovers' in p['tags']) for p in paths]
 out=dict(n=len(rows),counts=Counter(t for p in paths for t in p['tags']),paired=estimate(pair,2.242),
    terms={m:component(m) for m in 'HK'},contrast=contrast,ci=bootstrap(x),median=st.median(x),
    trim=[st.mean(x[j] for j in ix[i:]) for i in [1,5]],top=ix[:5],rawTail=[[min(x),max(x)],sum(x)],
    low=estimate(low),utility=estimate(alt),sub=sub,paths=paths,clock={m:timechange(rows,m) for m in 'HKC'},
    modes=bymode(rows,'HKC',['3','4','5','6','lo','hi','n','work']))
 print(arm,len(rows),'HK4',contrast['HK']['4'],'45',contrast['HK']['45'],'seconds',sum(t['ordinary']+t['analyst'] for t in rows))
 put('results/'+arm+'.json',out)
if __name__=='__main__':
 for a in sys.argv[1:]:analyze(a)
