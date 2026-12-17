from pathlib import Path
import subprocess as sp,json,csv,hashlib,statistics as st,time
assert __debug__
def timed(label,i,task,arm,n,d,ev,pvs,methods,seed,size,struct):
    exe=Path(f'../out/time{i}.exe')
    assert hashlib.sha256(exe.read_bytes()).hexdigest()==json.loads(Path('build.json').read_text())[f'time{i}'][3]
    path=Path('raw',label+str(i)+'.csv')
    t=time.perf_counter()
    with path.open('xb') as f,path.with_suffix('.log').open('xb') as log:
        sp.run([str(exe),task,arm,str(n),str(d),str(ev),str(pvs),','.join(map(str,methods)),str(seed),str(size)],stdout=f,stderr=log,check=True,timeout=220)
    print(label,i,round(time.perf_counter()-t,2),flush=True)
    ref={(x['game'],x['method']):x for x in csv.DictReader(open('raw/'+struct+'.csv'))}
    for x in csv.DictReader(path.open()):
        a=ref[x['game'],x['method']]
        assert all(int(x[k])==int(a[k])*int(x['reps']) for k in ('n','value','key')),x
if __name__=='__main__':
    from develop import pool
    for i in (0,1):
        timed('devtime',i,'grid','dev',256,4,0,0,pool,8400+i,32,'dev')
        timed('cal',i,'cal','dev',48,4,0,0,[0,0],8410+i,2,'dev')
