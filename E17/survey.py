"""Sequestered survey. No dependency from any player or selector."""
from collect17 import *
import statistics as stats
def strata(a):
 raw,_=packed('time',a,'Axiom');cells=defaultdict(list);p=read17('policy.json')
 for row in raw:
    if not row['lo']:continue
    x=row['proof'][2][0]
    key='buy' if row['hi'] else 'confident' if row['ok'] and x<.18 else 'keep' if row['ok'] else 'reject'
    cells[key].append(row['i'])
 rng=random.Random(seed(a)+900)
 plan={}
 for k,ids in sorted(cells.items()):
    n=len(ids)
    size=min(n,max(75,math.ceil(n*(.60 if k=='confident' else .34))))
    pick=rng.sample(ids,size);u=min(size,max(20,math.ceil(size*.22)))
    plan[k]=dict(N=n,n=size,extra=u,ids=pick)
 return plan
def frame():
 put('survey/frame.json',{a:strata(a) for a in 'abc'})
def audit(a,j):
 pin(j)
 raw,_=packed('time',a,'Axiom')
 frame=read17('survey/frame.json')[a]
 with teacher() as e:
    for k,x in frame.items():
        for ij,i in enumerate(x['ids']):
            path=f'survey/{a}/{i}.jsonl'
            file=root17/path
            if file.exists():
                assert ledger(path)[-1]['event']=='closed';continue
            log=Stream(path);row=raw[i]
            log.log('begin',a=a,i=i,stratum=k,again=ij<x['extra'],pi=x['n']/x['N'])
            if not row['hi']:request(log,e,i,row['r'],60000)
            if ij<x['extra']:request(log,e,i,row['r'],180000)
            log.log('closed');log.handle.close()
def est(groups,col,high=False):
 total=weight=variance=0
 for key,(pop,rows) in groups.items():
    values=[z[col] for z in rows if col in z]
    n=len(values);assert n and (n>1 or n==pop)
    total+=pop*st.mean(values);weight+=pop
    if pop>n:variance+=pop**2*(1-n/pop)*st.variance(values)/n
 v=total/weight;d=1.96*variance**.5/weight
 return [v,v-d,v+d]
def report():
 p=read17('policy.json');groups={};example=[];seconds=0;calls=0
 for a in 'abc':
    assert strata(a)==read17('survey/frame.json')[a]
    raw,_=packed('time',a,'Axiom')
    for k,g in strata(a).items():
        mat=[]
        for ij,i in enumerate(g['ids']):
            rec=ledger(f'survey/{a}/{i}.jsonl')
            t=raw[i];r=t['r'];c=t['lo']
            def answer(n):return [v['value'] for v in rec if v['event']=='answer' and v['n']==n]
            d=t['hi'] or answer(60000)
            h=answer(180000)
            assert len(d)==2 and len(h)==2*(ij<g['extra'])
            seconds+=rec[-1]['t']/1000;calls+=len(d)*(not t['hi'])+len(h)
            x=t['proof'][0];pr,u,cost=t['proof'][2]
            lo=gap(c);hi=gap(d);flip=lo*hi<0
            change=correction(c,d);important=flip and abs(hi)>=35
            tariff=sum(v['ms'] for v in d)
            metrics=dict(correction=change,flip=int(flip),close=int(abs(lo)<12),strong=int(important),big=int(abs(cap(lo)-cap(hi))>=35),wasted=1-change,
                paid=int(bool(t['hi'])),cost=tariff,priceError=abs(tariff-cost),baseError=abs(tariff-p['meanCost']),correctCost=change*tariff,
                boughtCorrect=int(t['hi']!=[])*change,missedImportant=int(important and not t['hi']),capturedCost=int(bool(t['hi']))*change*tariff,
                brier=(change-pr)**2,constant=(change-p['rate'])**2,brierGain=(change-p['rate'])**2-(change-pr)**2,
                meanForecast=pr,materialAtZero=int(abs(lo)<12 and change),mate=int(mate(c) or mate(d)),priority=u)
            if h:
                metrics.update(lateFlip=int(hi*gap(h)<0),doubleFlip=int(flip and hi*gap(h)<0),
                   deepCloser=int(abs(cap(hi)-cap(gap(h)))<abs(cap(lo)-cap(gap(h)))),cheapCloser=int(abs(cap(hi)-cap(gap(h)))>abs(cap(lo)-cap(gap(h)))))
            metrics['id']=i;mat.append(metrics)
            example.append([a,i,k,lo,hi,gap(h) if h else None,pr,change,important])
        groups[a+'-'+k]=[g['N'],mat]
 def summarize(sub):
    result={k:est(sub,k) for k in next(iter(sub.values()))[1][0] if k!='id'}
    return result
 out={k:summarize({s:t for s,t in groups.items() if s.endswith('-'+k)}) for k in sorted(set(s.split('-')[1] for s in groups))}
 out['all']=summarize(groups)
 for a in 'abc':out[a]=summarize({s:t for s,t in groups.items() if s.startswith(a)})
 bins=[]
 for i in range(5):
    active=[(v[0]/len(v[1]),q) for v in groups.values() for q in v[1] if int(q['meanForecast']*5)==i]
    if active:
        bins.append([i,len(active),*[sum(w*q[k] for w,q in active)/sum(w for w,q in active) for k in ['meanForecast','correction']]])
 put('results/survey.json',dict(summary=out,sample=example,groups=groups,calls=calls,seconds=seconds,calibration=bins))
 print('audit',len(example),calls,seconds,out['all']['brierGain'])
if __name__=='__main__':
 if sys.argv[1]=='frame':frame()
 elif sys.argv[1]=='report':report()
 elif sys.argv[1]=='lane':audit(sys.argv[2],int(sys.argv[3]))
 else:launch0=[sp.Popen([sys.executable,'-B',__file__,'lane',a,str(j)]) for a,j in zip('abc',[2,6,10])];assert not any([p.wait() for p in launch0])
