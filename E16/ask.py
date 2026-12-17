"""Evidence-only selector. Callback exposes exactly one answer per request."""
from collect import *
from make16 import partial
def fresh(row,v):
 if None in v or not all(t['x'] for t in v):return row
 return dict(row,B=difference([t['x'] for t in v]))
def replaced(data,log):
 pairs={e['slot']:e['answers'] for e in log['trace']}
 return [fresh(r,pairs[r['slot']]) if r['slot'] in pairs else r for r in data]
def consequences(r,v,w):
 orig=dot(w,r['B']);new=dot(w,fresh(r,v)['B'])
 def err(x):return min(250,abs(r['target']-x))+25*(x*r['target']<=0)
 benefit=err(orig)-err(new)
 return benefit+min(benefit,0)
def primitive(r,w):
 old=r['old']
 p=dot(w,r['B']);gap=r['gap']
 n=[u['it']['n'] for u in old]
 drift=[dot(w,u['x'])-u['it']['score'] for u in old]
 x=[1,abs(p)/50,gap/50,abs(p-gap)/50,abs(p-r['target'])/100,int(p*r['target']<=0),int(p<0),abs(r['target'])/100,
    math.log1p(sum(n))-8,max(n)/sum(n),sum(len(u['it']['pv']) for u in old)/6,max(map(abs,drift))/50]
 i=max(range(2),key=lambda k:(abs(drift[k])+10)/(2000+n[k]))
 return x,i
def reveal(r,y,w,j):
 old=r['old'][j];pv=old['it']['pv']
 return [int(not y['x']),int(pv[1:2]!=y['it']['pv'][1:2]),int(pv!=y['it']['pv']),abs(y['it']['score']-dot(w,old['x'])),y['it']['n']]
def ridge(X,y):
 import itertools
 cols=list(zip(*X))
 A=[[dot(c,d)+10*(i==j and i!=0) for j,d in enumerate(cols)]+[dot(c,y)] for i,c in enumerate(cols)]
 for i,v in enumerate(A):
    A[i]=[x/v[i] for x in v]
    for j,u in enumerate(A):
        if i!=j:A[j]=[a-b*u[i] for a,b in zip(u,A[i])]
 return [v[-1] for v in A]
def priority(rule,x,policy):
 if rule=='Margin':return -x[1]
 if rule=='Instability':return (1+x[3])*(1+x[8]*.08)/(.2+x[1])
 return dot(x,policy['beta'])/max(.8,dot(x,policy['price']))
def decide(k,y):
 j,lim,sgn=k
 return not y[0] and (j<0 or sgn*(y[j]-lim)>=0)
def schedule(data,w,rule,policy):
 seq=[]
 for r in data:
    x,j=primitive(r,w)
    seq.append((priority(rule,x,policy),r['game'],j,r,x))
 seq.sort(key=lambda s:(-s[0],s[1]))
 if rule=='Uniform':random.Random(16553).shuffle(seq)
 return seq
def spend(data,w,rule,policy,ask,cap=None,record=None):
 start=time.perf_counter()
 events=[];rng=random.Random(16903)
 seq=schedule(data,w,rule,policy)
 overhead=(time.perf_counter()-start)*1000
 spent=overhead
 for i,(priority0,_,j,r,x) in enumerate(seq):
    if record is not None and i>=len(record):break
    if record is None and cap is not None and cap-spent<policy['unit']:break
    v=[None,None]
    v[j]=ask(r,j);spent+=v[j]['ms']
    t=time.perf_counter()
    signal=reveal(r,v[j],w,j)
    y=rng.choice(policy['scramble']) if rule=='Shuffle' else signal
    adapt=rule in ('Shuffle','Axiom','Low','High')
    want=decide(policy['gate'],y) if adapt else True
    second=want and (record[i]['answers'][1-j] is not None if record is not None else cap is None or cap-spent>=policy['unit'])
    extra=1000*(time.perf_counter()-t);spent+=extra;overhead+=extra
    if second:
        v[1-j]=ask(r,1-j);spent+=v[1-j]['ms']
    events.append(dict(slot=r['slot'],x=x,j=j,priority=priority0,signal=y,want=want,answers=v,elapsed=spent))
    if want and not second:break
 return dict(trace=events,overhead=overhead,spent=spent,cap=cap)
def data16(a):return [r for r in rows16(a)[:1000] if r['ok']]
def complete(a,sham=False):
 w=prior if sham else partial(a)
 m='H' if sham else 'mid'+a
 rows=data16(a);start=time.perf_counter()
 with ExitStack() as s:
    c=client(m,s);startup=time.perf_counter()-start
    out=[]
    for r in rows:
        v=[branch(c,r['path'],u,w) for u in r['moves']]
        if sham:
            for e,q in zip(v,r['old']):
                assert e['x']==q['x'] and all(e['it'][k]==q['it'][k] for k in ('pv','d','score','kind','n'))
        out.append(dict(slot=r['slot'],answers=v))
 save('actions/'+a+('Sham' if sham else 'Full')+'.json',dict(trace=out,spent=sum(t['ms'] for e in out for t in e['answers']),overhead=0,startup=startup,elapsed=time.perf_counter()-start))
if __name__=='__main__':
 pin(2)
 complete('policy')
