"""Offline estimator. Reads only calibration, training and public grid metadata."""
import csv,statistics as st,random,time,json,sys,hashlib
from pathlib import Path
M='arithmetic vector word dense compact increment hybrid exact conservative masked predict group2 group3 shuffle polynomial'.split()
conv=M[:7]
generated=['group2','shuffle','polynomial']
manual=['word','compact','increment']
def grid():
    i=0
    for k in (1,4,16):
        for mode in 'IDST':
            for mix,q in zip(('balanced','quiet','local','broad','cluster'),(1,.25,1,.5,.125)):
                if mode=='T' and mix in ('balanced','quiet'):continue
                yield i,k,mode,mix,q
                i+=1
def read(name):
    records={}
    for row in csv.DictReader(open(name+'.csv')):
        if int(row['trial']):
            records.setdefault(int(row['id']),{}).setdefault(row['method'],[]).append(int(row['ns']))
    return records
def cheap(k,mode,mix,q,c):
    # Model the *extra* work over common source application, in ns/edge.
    serial=mode=='D'
    rand=c['chase1K'] if serial else c['small']
    bit=c['chain'] if serial else c['scalar']
    load=rand if serial else max(.01,rand-c['seq'])
    br=max(0,c['branch50']-c['mask50'])
    full=q*k*bit
    word=(c['pext']+3*bit)
    vec=2*c['avx2']*16+c['pext']
    rebuild=load if k==1 else word
    p=7/8*(mix=='broad')+7/144
    local=7/8*(mix=='local')+8/144
    root=1/dict(I=1,D=64,S=16,T=16)[mode]
    return dict(arithmetic=full,word=q*word,compact=q*k*load,vector=q*vec,
                increment=root*rebuild+p*rebuild+local*(load+c['inc16'])+br*min(p,1-p)*2)
def calibrate():
    c={}
    for r in csv.DictReader(open('cal.csv')):
        if int(r['block']):c.setdefault(r['name'],[]).append(int(r['ns'])/int(r['n']))
    return c
def make():
    import_start=time.perf_counter_ns()
    c=calibrate()
    train=read('dev')
    assert len(train)==18
    dev={(k,a,s):train[i] for i,k,a,s,q in grid() if i in train}
    best=lambda ids:min(conv,key=lambda m:sum(st.median(train[i][m]) for i in ids))
    fixed=best(list(train))
    widths={k:best([i for i,x,*_ in grid() if i in train and x==k]) for k in (1,4,16)}
    rows={};rng=random.Random(98671)
    policies=[0]*54
    for i,k,mode,mix,q in grid():
        if i in train:continue
        lo,hi=[dev[k,mode if mode!='T' else 'S',p] for p in ('quiet','balanced')]
        w=max(0,(q-.25)/.75)
        interp=lambda a,b:(1-w)*a+w*b
        t=time.perf_counter_ns()
        score={m:interp(st.median(lo[m]),st.median(hi[m])) for m in M}
        a,b=sorted(score,key=score.get)[:2]
        gap=score[b]/score[a]-1
        fallback=min(conv,key=lambda m:st.median(lo[m])+st.median(hi[m]))
        pick=fallback if gap<.03 else a
        policies[i]=M.index(pick)
        spent=time.perf_counter_ns()-t
        # Range over paired development block interpolants. Not a predictive interval.
        vals=[{m:interp(lo[m][j],hi[m][j]) for m in M} for j in range(7)]
        spread=[v[pick]/min(v.values())-1 for v in vals]
        costs=[cheap(k,mode,mix,q,{m:x[j] for m,x in c.items()}) for j in range(11)]
        est={m:st.median([v[m] for v in costs]) for m in costs[0]}
        analytic=min(est,key=est.get)
        rows[i]=dict(k=k,mode=mode,mix=mix,q=q,score=score,gap=gap,first=a,primary=pick,
          fallback=fallback,chosen_by_fallback=gap<.03,dev_regret=[min(spread),max(spread)],
          analytic=analytic,est=est,analytic_votes=sum(min(v,key=v.get)==analytic for v in costs),
          fixed=fixed,width=widths[k],hand='compact' if k==1 else 'word',
          random=rng.choice(M),draw=rng.sample(M,3),policy_build_ns=spent)
    out=' '.join(map(str,policies))
    Path('policy.txt').write_text(out)
    Path('forecast.json').write_text(json.dumps(rows,indent=2))
    print('18 training cases',fixed,widths,'36 held out, formation ns',time.perf_counter_ns()-import_start)
if __name__=='__main__':make()
