from pathlib import Path
from collections import Counter,defaultdict
import csv,sys,json,time,subprocess as sp,hashlib
assert __debug__
raw=Path('raw')
def rows(f):
    with open(f,newline='') as t:yield from csv.DictReader(t)
def bench(name,i,task,arm,n,d,ev,ids,seed,size=8,q=1):
    path=raw/(name+str(i)+'.csv')
    if path.exists():return
    exe=Path('../out/e9/time'+str(i)+'.exe')
    assert hashlib.sha256(exe.read_bytes()).hexdigest()==json.load(open('build.json'))['time'+str(i)][2]
    start=time.perf_counter()
    with path.with_suffix('.part').open('xb') as out:
        sp.run([exe,task,arm,str(n),str(d),str(ev),str(q),','.join(map(str,ids)),str(seed),str(size)],check=True,timeout=290,stdout=out)
    path.with_suffix('.part').rename(path)
    print(name,i,round(time.perf_counter()-start,3),flush=True)
def summary(f):
    totals=defaultdict(Counter)
    for r in rows('survey/'+f+'.csv'):
        totals[int(r['method'])].update({k:int(r[k]) for k in ['n','ev','ns','rework']})
    return totals
hand=list(range(18))+list(range(68,74))
def shortlist():
    a,b=map(summary,['train4','train5'])
    z={}
    for m in range(74):
        z[m]={k:sum(t[m][k]/t[0][k] for t in (a,b))/2 for k in ['n','ev','ns']}
        z[m]['penalty']=z[m]['n']+.1*sum(t[m]['rework']/t[0]['n'] for t in (a,b))/2
    first=min(range(44,68),key=lambda m:z[m]['n'])
    second=min((m for m in range(44,68) if m!=first),key=lambda m:z[m]['ns'])
    dev=summary('dev')
    human=sorted(set([0,1,8,17,min(hand,key=lambda m:dev[m]['n'])]+sorted(hand,key=lambda m:dev[m]['ns'])[:5]))
    return human,[19,first,second],z
def select():
    human,exp,z=shortlist()
    totals=Counter()
    for i in [0,1]:
        counts=Counter()
        for r in rows(raw/f'devtime{i}.csv'):
            if int(r['round'])<0:continue
            k=int(r['method']);counts[k]+=1;totals[k]+=int(r['ns'])
        assert counts==Counter({m:128 for m in human+exp})
    A,B=[min(pool,key=lambda m:(totals[m],m)) for pool in (human,exp)]
    return dict(A=A,B=B,W=min([A,B],key=lambda m:(totals[m],m)),hand=human,challengers=exp,
                devMS={str(m):v/4e6 for m,v in totals.items()},objectives=z)
if __name__=='__main__':
 if 'dev' in sys.argv:
    h,g,z=shortlist()
    print(h,g,flush=True)
    for i in [0,1]:
        bench('devtime',i,'grid','dev',64,5,0,h+g,9400+i)
        bench('cal',i,'cal','dev',24,5,0,[0,0],9410+i,2)
    obj=select()
    Path('nominees.json').write_text(json.dumps(obj,indent=2))
    print({k:v for k,v in obj.items() if k!='objectives'})
 if 'confirm' in sys.argv:
    obj=select()
    assert json.dumps(obj,indent=2)==Path('nominees.json').read_text()
    A,B,W=[obj[k] for k in 'ABW']
    for i in [0,1]:
        for a in ([0,1] if not i else [1,0]):
            arm=['test','replica'][a]
            for j,(kind,pair) in enumerate([('main',[A,B]),('bridge',[0,W]),('memory',[1,8])]):
                bench(arm+kind,i,'main',arm,256,5,0,pair,9500+100*i+10*a+j)
    for i in [1,0]:
        for a,arm in enumerate(['test','replica']):
            for j,(tag,k,d,ev,choices) in enumerate([
                ('5',32,5,0,hand+[A,B,19,200]),('4',96,4,0,[0,1,7,8,A,B,200]),('6',8,6,0,[0,1,8,A,B,200]),
                ('alt',32,5,1,[0,1,8,A,B]),('ray',32,5,2,[0,1,8,A,B])]):
                bench(arm+tag+'grid',i,'grid',arm,k,d,ev,list(dict.fromkeys(choices)),9800+i*100+10*a+j,4 if k==8 else 8)
