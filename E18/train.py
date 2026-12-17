"""Physical acquisition. Each action is committed before executing any dependent observation."""
from lab18 import *
from selector import *
class Stream:
 def __init__(self,file,carry=0):
    self.start=now()-carry/1000
    self.seq=0
    path=root18/file;path.parent.mkdir(parents=True,exist_ok=True)
    self.handle=path.open('xb')
 def t(self):return (now()-self.start)*1000
 def log(self,kind,**fields):
    row=dict(seq=self.seq,t=self.t(),event=kind,**fields)
    self.handle.write(json.dumps(row,separators=(',',':'),allow_nan=False).encode()+b'\n')
    self.handle.flush()
    self.seq+=1
def request(log,e,i,r,n):
 values=[]
 b=board(r['path'])
 for m in r['moves']:
    log.log('query',i=i,n=n,move=m)
    start=now()
    v=assess(e,b,m,n)
    log.log('answer',i=i,n=n,move=m,price=(now()-start)*1000,value=v)
    values.append(v)
 return values

def path18(task,a,k):return f'physical/{task}/{a}-{k}.jsonl'
def events(task,a,k):return loadlines(path18(task,a,k))
def packed(task,a,k):
 out={};fits=[]
 for e in events(task,a,k):
    if e['event']=='screen':out[e['i']]=dict(r=e['r'],i=e['i'],lo=[],hi=[])
    if e['event']=='answer':out[e['i']]['lo' if e['n']==12000 else 'hi'].append(e['value'])
    if e['event']=='label':out[e['i']].update(ok=e['ok'],target=e['y'])
    if e['event']=='fit':fits.append(e)
 return list(out.values()),fits
def records(a,k):
 r,f=packed('core',a,k)
 if a in rd('selection.json')['long']:
    y,h=packed('long',a,k);return r+y,f+h
 return r,f
def schedule():
 s=rd('selection.json')
 # One of each scaling arm per wave group, other pairs on opposite cores.
 jobs=[];order=s['fits'][:];rng=random.Random(18028);rng.shuffle(order)
 for n in range(8):
    jobs.append([['core',order[(4*n+j)%16],['Shallow','Stable'][(n//4+j)%2],2+2*((j+n//4*2)%4)] for j in range(4)])
 rng.shuffle(jobs)
 jobs.insert(4,[['core',a,'Deep',2+2*j] for j,a in enumerate(s['long'])])
 for n in range(3):
    jobs.append([['long',a,['Shallow','Stable','Deep'][(j+n)%3],2+2*((j+n)%4)] for j,a in enumerate(s['long'])])
 return jobs
def experiment(task,a,k,cpu):
 pin(cpu)
 ext=task=='long'
 log=Stream(path18(task,a,k),60000 if ext else 0)
 log.log('begin',task=task,a=a,k=k,cpu=cpu,utc=stamp())
 sample=book17(a) if task=='pilot' else book18(a)
 data=[];i=0
 if ext:
    prev,f=packed('core',a,k);i=len(prev);assert i==f[-1]['n']
    data=[dict(ok=z['ok'],target=z['target'],B=z['r']['B']) for z in prev if 'ok' in z]
    sample+=book18('x'+a)
 with ExitStack() as s,teacher() as e:
    c=open17(s,'H')
    log.log('ready',teacher=e.id,settings=[1,16],start=i)
    for deadline,reserve in ([(15000,650)] if task=='pilot' else [(300000,1500),(900000,3000)] if ext else [(15000,650),(30000,650),(60000,650)]):
        stop=deadline-reserve
        while log.t()<stop and i<len(sample):
            log.log('inspect',i=i,cut=stop)
            r=collect.screen(c,sample[i])
            log.log('screen',i=i,r=r)
            if r['reason']=='ok':
                low=high=None
                if k!='Deep':low=request(log,e,i,r,12000)
                if k!='Shallow':high=request(log,e,i,r,60000)
                ok,y=target(k,low,high)
                log.log('label',i=i,ok=ok,y=y)
                data.append(dict(ok=ok,target=y,B=r['B']))
            i+=1
        used=log.t()
        w=collect.fit(data)
        log.log('fit',n=i,retained=sum(t['ok'] for t in data),w=w,at=used,deadline=deadline,exhaust=i==len(sample))
        finish=log.t()
        log.log('saved',finish=finish)
        assert finish<=deadline
 log.log('closed',utc=stamp());log.handle.close()
def launch(cmds):
 jobs=[sp.Popen([sys.executable,'-B',__file__,'worker',*map(str,c)]) for c in cmds]
 codes=[p.wait() for p in jobs];assert not any(codes),codes
if __name__=='__main__':
 if sys.argv[1]=='worker':experiment(*sys.argv[2:5],int(sys.argv[5]))
 else:
    for j,block in enumerate(schedule()):
        if j<int(sys.argv[1]):continue
        t=now();print(stamp(),'start',j+1,'/12',block,flush=True)
        launch(block)
        print(stamp(),'completed',j+1,now()-t,flush=True)
