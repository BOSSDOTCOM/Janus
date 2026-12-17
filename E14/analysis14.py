from probe import *
from math import comb,tanh,ceil
from collections import Counter
def tail(x):
 s=sorted(x,reverse=True)
 return dict(mean=st.mean(x),median=st.median(x),worst=s[0],top10=st.mean(s[:ceil(len(x)/10)]),severe=sum(t>=100 for t in x))
def compare(cases):
 def sign(x):return (x>0)-(x<0)
 z=[r for r in cases if r['c']!=r['d']]
 a=[r['D']-r['C'] for r in z];n=len(cases)
 neg=sum(t<=-100 for t in a);pos=sum(t>=100 for t in a)
 p=min(1,2*sum(comb(neg+pos,j) for j in range(min(neg,pos)+1))/2**(neg+pos))
 return dict(n=n,different=len(a),Dbetter=sum(t>0 for t in a),Cbetter=sum(t<0 for t in a),Dbad=neg,Cbad=pos,p=p,
        change=sum(sign(r['low'])!=sign(t) for r,t in zip(z,a)),reverse=sum(t*r['low']<0 for r,t in zip(z,a)),
        meanDminusC=sum(a)/n,bounded=sum(tanh(r['D']/200)-tanh(r['C']/200) for r in z)/n,
        depth=dict(C=sum(r['cd']>r['dd'] for r in z),D=sum(r['cd']<r['dd'] for r in z),same=sum(r['cd']==r['dd'] for r in z)),
        near=sum(abs(r['C'])<=50 or abs(r['D'])<=50 for r in z),protectC=sum(r['C']>=-50 and r['D']<-150 for r in z),
        protectD=sum(r['D']>=-50 and r['C']<-150 for r in z),convertC=sum(r['C']>=150 and r['D']<50 for r in z),
        convertD=sum(r['D']>=150 and r['C']<50 for r in z))
def case(k,r,mode,n,low,old=False):
 t=r['tests'];c,d=[t[m][mode] for m in 'CD']
 def score(m,l):
    if old and l==n:
        return get('old/'+k+'.json')[m]['cp'] if c['move']!=d['move'] else None
    return r['labels'][str(l)]['forced'][m]['cp']
 return dict(key=k,c=c['move'],d=d['move'],cd=c['iters'][-1]['d'],dd=d['iters'][-1]['d'],C=score(c['move'],n),D=score(d['move'],n),low=score(d['move'],low)-score(c['move'],low))
def historical():
 rows=[]
 for a,n in [('test',64),('rep',50)]:
    loss=data(a+'40000.json')
    diff=[d-c for c,d in zip(loss['Ctime']['loss'],loss['Dtime']['loss'])]
    print(a,sum(diff),max(diff),diff.index(max(diff)),sum(diff)-max(diff))
    for i in range(n):rows.append(case(a+str(i),data(f'scan/{a}/{i}.json'),'t',200000,40000,True))
 z=compare(rows);save('previous.json',dict(summary=z,rows=rows));print(z)
def investigate(arm):
 raw={p.stem:json.load(open(p)) for p in sorted((root14/'probe').glob(arm+'*.json'))}
 assert len(raw)==40
 out={}
 for mode in ['t','d','n','twice','more','deep']:
    rows=[case(k,r,mode,60000,12000) for k,r in raw.items()]
    out[mode]=dict(rows=rows,summary=compare(rows))
    for m in models:
        if mode not in rows0(raw)['tests'][m]:continue
        gaps=[];depth=[];wall=[];nodes=[];first=[];correct=[];scores=[]
        for r in raw.values():
            h=r['labels']['60000'];v=r['tests'][m][mode]
            f={u:t['cp'] for u,t in h['forced'].items()}
            gaps.append(max(f.values())-f[v['move']]);depth.append(v['iters'][-1]['d'])
            wall.append(v['wall']);nodes.append(v['iters'][-1]['n'])
            first.append(v['move']==h['free']['pv'][0])
            correct.append(v['move']!=r['tests']['A']['d' if mode=='d' else 't']['move'])
            scores.append(v['iters'][-1]['score'])
        out[mode][m]=dict(**tail(gaps),cap=st.mean(min(x,500) for x in gaps),depth=st.mean(depth),ms=st.mean(wall),completed=st.mean(nodes),agree=sum(first),diffA=sum(correct))
 out['work']={}
 for m in ['A','C','K','D','H']:
    v=[r['tests'][m]['work'] for r in raw.values()]
    def total(k):return sum(z[k] for z in v)
    out['work'][m]=dict(evals=total('evals'),visits=total('total'),unfinished=1-total('completed')/total('total'),worker=v[0]['worker'],table=v[0]['table'],hits=total('hits'),us=total('us'))
 z=[r for r in raw.values() if r['tests']['C']['t']['move']!=r['tests']['D']['t']['move']]
 def move(r,m,k):return r['tests'][m][k]['move']
 out['recovery']={k:dict(converge=sum(move(r,'C',k)==move(r,'D',k) for r in z),DfindsC=sum(move(r,'D',k)==move(r,'C','t') for r in z),matchDepth=sum(r['tests']['D'][k]['iters'][-1]['d']>=r['tests']['C']['t']['iters'][-1]['d'] for r in raw.values())) for k in ('more','twice','deep','d','t')}
 out['impact']={}
 w=data('models.json')['D']['w']
 for m,(i,j) in groups.items():
    stats=Counter()
    for r in raw.values():
        def parts(y):return [a*b for a,b in zip(y,w)]
        def value(y):return sum(parts(y)[i:j])
        x=r['x'];v=x['root'];b=board(r['path']);orig=both(b,b.turn)
        stats['active']+=value(v)!=0;stats['abs']+=abs(value(v))
        ranks=[(sum(parts(y)),sum(parts(y))-value(y)) for u,y in x.items() if u!='root']
        stats['staticFlip']+=any((u-x1)*(v1-y1)<0 for u,v1 in ranks for x1,y1 in ranks)
        for mm in list(b.legal_moves):
            b.push(mm);v2=both(b,not b.turn);b.pop()
            stats['transitions']+=1
            stats['change']+=value(v)!=value([u-v0 for u,v0 in zip(*v2)])
        t=r['tests'];a=move(r,'D','d');q=move(r,m,'d')
        f=r['labels']['60000']['forced']
        delta=f[a]['cp']-f[q]['cp']
        stats['score']+=t['D']['d']['iters'][-1]['score']!=t[m]['d']['iters'][-1]['score']
        stats['move']+=a!=q;stats['help']+=delta>0;stats['hurt']+=delta<0
        stats['net']+=delta;stats['max']=max(stats['max'],delta);stats['min']=min(stats['min'],delta)
    out['impact'][m]=stats
 save(arm+'Summary.json',out)
def rows0(d):return next(iter(d.values()))
def timings():
 rng=random.Random(1401);z={}
 for p in sorted((root14/'bench').glob('*.json')):
    a=json.load(open(p));assert len(a)==80
    def paired(m):
        return [q[m]['wall']+v[m]['wall'] for (_,_,q),(_,_,v) in zip(a[::2],a[1::2])]
    d=paired('D');h=paired('H')
    def rate(t):return 1-sum(v for u,v in t)/sum(u for u,v in t)
    q=list(zip(d,h));bs=sorted(rate(rng.choices(q,k=40)) for _ in range(10000))
    z[p.stem]=dict(ms={m:sum(paired(m)) for m in a[0][2]},save=rate(q),ci=[bs[249],bs[9749]],wins=sum(u>v for u,v in q),worst=max(v-u for u,v in q))
 save('time.json',z)
if __name__=='__main__':
 pin(10);historical()
 if 'old' not in sys.argv:
    for a in ('main','second'):investigate(a)
    timings()
