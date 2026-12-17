"""Second reconstruction. Needs none of the main analysis, chess PGN reader or statistical code."""
from pathlib import Path
from collections import Counter,defaultdict
import math,hashlib,re,json,random,sys
here=Path(__file__).resolve().parent
home=here.parent
def load(p):return json.loads((here/p).read_bytes())
def filehash(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def save(path,x):
 data=json.dumps(x,separators=(',',':'),allow_nan=False).encode()
 p=here/path;p.parent.mkdir(exist_ok=True,parents=True)
 if p.exists():assert p.read_bytes()==data
 else:
    with p.open('xb') as f:f.write(data)
def require(v,s):
 if not v:raise ValueError(s)
def qstudent(n,level):
 # Numeric normalized density in original t space, independently of trigonometric recurrence.
 v=n-1
 norm=math.gamma((v+1)/2)/(math.sqrt(v*math.pi)*math.gamma(v/2))
 def cdf(y):
    h=y/2048
    def f(i):return (1+(i*h)**2/v)**(-(v+1)/2)
    return .5+norm*(h/3)*(f(0)+f(2048)+sum((2+2*(i%2))*f(i) for i in range(1,2048)))
 left=0.;right=6.
 for _ in range(46):
    y=(right+left)/2
    if cdf(y)<.5+level/2:left=y
    else:right=y
 return (right+left)/2
def hashed(k):
 b=(home/k).read_bytes()
 s=hashlib.sha256(b[:-64]).hexdigest()
 require(b[-64:]==s.encode(),'weight footer')
 return s
def extract(body,authors,index,labels,reported):
 tags=dict(re.findall(r'^\[(\w+) "(.*)"\]$',body,re.M))
 require(tags['TimeControl']=='0.5+0.006','wrong clock')
 require((tags['White'],tags['Black'])==labels,'wrong color')
 for tag,side in zip(('White','Black'),labels):
    require(tags['Engine'+tag+'Name']=='Janus 0.1','other program')
    require(tags['Engine'+tag+'Author']==authors[side],'identity')
 result=tags['Result']
 require(result==reported[0] and body.strip().endswith(result),'result mismatch')
 forfeit=tags['Termination']=='time forfeit'
 require(forfeit==('loses on time' in reported[1]),'missing forfeit')
 require(tags['Termination'] in ('normal','time forfeit'),'other termination')
 comments=re.findall(r'\{([^}]*)\}',body)
 require(len(comments)==int(tags['PlyCount']),'tags')
 left=[506,506]
 meta=[Counter(),Counter()];flags=[]
 for j,t in enumerate(comments):
    if t=='book':continue
    ply=re.search(r' *(\d+)\.(\d{3})s, tl=(-?\d+)\.(\d{3})s, latency=(\d+)\.(\d{3})s, n=(\d+)',t)
    require(ply,'clock syntax')
    a,b,c,d,e,f,n=map(int,ply.groups())
    used=a*1000+b;balance=c*1000+d;latency=e*1000+f
    side=j%2;remaining=left[side]-used
    if j==len(comments)-1 and forfeit:
        require(balance==0 and remaining<0,'wrong last flag')
        over=re.search(r'\((\d+)ms overrun\)',reported[1])
        require(over and int(over[1])==-remaining,'loss time')
        require(result==('0-1' if not side else '1-0'),'time outcome')
        flags.append([labels[side],j,-remaining])
    else:
        require(balance==remaining+6,('time balance',index,t,remaining))
    left[side]=balance
    dp=re.search(r'/(\d+) ',t)
    meta[side].update(time=used,node=n,depth=int(dp[1]) if dp else 0,n=1,missing=int(dp is None),lat=latency)
 score={'1-0':2,'0-1':0,'1/2-1/2':1}[result]
 if labels[0]!='Janus':meta.reverse();score=2-score
 return dict(index=index,units=score,white=labels[0]=='Janus',plies=len(comments),metrics=meta,flags=flags)
def direct(folder,leader):
 sides=('Janus','Control')
 stream=here/folder/'games'
 data=[]
 roster=load(folder+'/schedule.json')
 for wave,w in enumerate(roster):
    authors={}
    for j,slot in enumerate(w['players']):
        if slot['kind']=='H':
            require(filehash(home/'E14/bin/new.exe')==slot['exe'],'H pin')
            authors[sides[j]]='Project Janus'
            continue
        ident=hashed(slot['file'])
        require(ident==slot['digest'] and filehash(home/slot['file'])==slot['sha'],'model mismatch')
        fmt=(home/slot['file']).read_bytes()[:4]
        require(fmt in [b'JN20',b'JA20'],'format')
        if leader:
            who=['Neural',w['contrast']][j]
            require(slot['kind']==who and slot['file']=='E20/fits/'+w['fit']+'/'+who+'/model.jn','assignment')
            require(filehash(here/'players'/(who+'-native.exe'))==slot['exe'],'binary')
        authors[sides[j]]='Project Janus '+('NNUE ' if fmt==b'JN20' else 'ADD ')+ident
    for lane in range(5):
        tag=w['tag']+'-'+str(lane)
        d=stream/tag
        config=load(folder+'/config/'+tag+'.json')
        require(config['concurrency']==1 and int(config['cpus'])==2+2*lane,'affinity')
        require(config['reverse']==bool((wave+lane)%2),'launch')
        if leader:
            r=list(range(w['start']+20*lane,w['start']+20*(lane+1)))
            random.Random(409692+wave*5+lane).shuffle(r)
        for batch,p in enumerate(sorted(d.glob('b???'))):
            starts=[int(t) for t in re.findall(r'\[Event "Opening (\d+)"\]',(p/'book.pgn').read_text())]
            if leader:require(starts==r[10*batch:10*batch+10],'mapping')
            text=(p/'manager.log').read_text(errors='replace')
            require('Finished match' in text and not re.search(r'Crashed:\s+[1-9]',text),'crash')
            reports=re.findall(r'Finished game \d+ \([^)]*\): (\S+) \{(.*?)\}',text)
            games=(p/'games.pgn').read_text(encoding='utf-8').split('[Event "')[1:]
            require(len(games)==len(reports)==2*len(starts)==20,'gaps')
            for i,s in enumerate(games):
                flip=(wave+lane+batch+i)%2
                q=extract('[Event "'+s,authors,starts[i//2],sides[::1-2*flip],reports[i])
                q.update(tag=tag,slot=20*batch+i,fit=w['fit'],k=w['contrast'],lane=lane,quarter=wave//24)
                data.append(q)
 return data
def compare(data,first):
 expected={(q['tag'],q['slot']):q for q in first}
 assert len(expected)==len(data)
 for q in data:
    v=expected.pop((q['tag'],q['slot']))
    assert q['k']==v['contrast'] and q['units']==round(2*v['point'])
    assert bool(q['flags'])==v['timeLoss']
    for k in ['white','index','fit','plies','lane','metrics']:assert q[k]==v[k],(q['tag'],q['slot'],k,q[k],v[k])
 assert not expected
def report(data,intervals,k):
 by=defaultdict(dict)
 for v in data:
    i=v['index'];require(i//200==int(v['fit'][1:]),'wrong player')
    require(v['white'] not in by[i],'duplicate Color')
    by[i][v['white']]=v['units']
 require(set(by)==set(range(4800)) and all(len(t)==2 for t in by.values()),'pair set')
 u=[sum(by[i].values()) for i in range(len(by))]
 WDL=Counter(q['units'] for q in data);P=Counter(u)
 a=[sum(u[j:j+200])/800 for j in range(0,len(u),200)]
 q=load('results/games.json')[k]
 assert q['wdl']==[WDL[j] for j in [2,1,0]] and q['bins']==[P[i] for i in range(5)]
 assert a==[q['means'][f'f{j:02}'] for j in range(24)]
 n=len(a);mu=sum(u)/19200
 se=math.sqrt(sum((v-mu)**2 for v in a)/(n*(n-1)))
 results={}
 for name,coef in intervals.items():
    lo=mu-coef*se;hi=mu+coef*se
    def logit(p):return None if p<=0 or p>=1 else (math.log(p)-math.log1p(-p))*400/math.log(10)
    limits=[lo,hi];elo=[logit(u) for u in limits]
    y=q[name]
    assert max(abs(y[k]-v) for k,v in [('mean',mu),('lower',lo),('upper',hi)])<1.e-10
    for i,j in zip(y['bounds'],elo):assert (j==i if j is None else abs(i-j)<1e-6)
    results[name]=dict(score=mu,limits=limits,elo=elo)
 # Stress tests, not an alternative promotion test. Common unobserved offset to erase lower limit.
 p=q['checks']
 robust=math.sqrt(sum(p[t]['se']**2 for t in ('family','lane','quarter','month','first','fit')))
 return dict(results=results,pairs=len(u),se=se,summedClusterSE=robust,adverseOffset=results['protected']['limits'][0]-.5,
    flags=[(v['tag'],v['slot'],v['flags']) for v in data if v['flags']])
def execute(folder):
 yes=folder=='protected'
 if yes:require((here/'lock-evidence.json').exists(),'too early')
 ts={k:qstudent(24,x) for k,x in [('ordinary',.95),('protected',.975)]}
 assert abs(ts['protected']-2.3978750647)<1.e-9
 r=direct(folder,yes)
 compare(r,load(f'checks/{folder}-ledger.json'))
 out=dict(n=len(r),plies=sum(q['plies'] for q in r),coefs=ts,timeouts=sum(bool(q['flags']) for q in r))
 if yes:
    for k in ('H','Additive'):out[k]=report([t for t in r if t['k']==k],ts,k)
 save(('results' if yes else 'verification')+'/direct.json',out)
 print('Independent tags, every clock, points and fit intervals',len(r),out['plies'],out['timeouts'],ts)
if __name__=='__main__':execute(sys.argv[1])