from pathlib import Path
from datetime import datetime
import subprocess,time,sys,hashlib
def stamp():return datetime.now().astimezone().isoformat()
def manifest():
    names=['Protocol.md','protocol.freeze','cal.cpp','run.py','analysis.py','cal0.exe','cal1.exe','../../engine/board.h','../../engine/tactical.h','../../E6/corpus/roots.txt','../../E6/corpus/trace.txt']
    return ''.join(hashlib.sha256(Path(n).read_bytes()).hexdigest()+'  '+n+'\n' for n in names)
if sys.argv[1]=='build':
    for i in range(2):
        exe='cal%d.exe'%i
        cmd=['clang++','-std=c++20','-O3','-march=native','-Wall','-Wextra','-DLAYOUT='+str(i),'cal.cpp','-o',exe]
        if i:cmd.append('-falign-functions=64')
        print(*cmd)
        subprocess.run(cmd,check=True)
        with open('verify%d.txt'%i,'wb') as out:subprocess.run([exe,'-1'],check=True,stderr=out)
elif sys.argv[1]=='lock':
    with open('candidate.freeze','x') as sink:sink.write(stamp()+'\n'+manifest())
elif sys.argv[1]=='collect':
    if Path('candidate.freeze').read_text().split('\n',1)[1]!=manifest():raise RuntimeError('changed')
    started=time.perf_counter()
    with open('run.log','x') as logs:
        for p in range(3):
            for i in ([0,1] if p%2==0 else [1,0]):
                name=f'period{p}_layout{i}'
                print(stamp(),name,file=logs,flush=True)
                with open(name+'.csv','xb') as data,open(name+'.txt','xb') as log:
                    subprocess.run([f'cal{i}.exe',str(p)],stdout=data,stderr=log,check=True,timeout=max(.01,80-(time.perf_counter()-started)))
                print(stamp(),name,'done',file=logs,flush=True)
                print(name,'done',flush=True)
else:raise ValueError('build, lock or collect')
