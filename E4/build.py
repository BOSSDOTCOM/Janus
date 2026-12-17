import subprocess as sp,sys,hashlib,time,json,re
from pathlib import Path
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def invoke(args,log,err=None):
    start=time.perf_counter()
    with open(log,'wb') as f,open(err or log+'.err','wb') as g:
        r=sp.run(args,stdout=f,stderr=g,timeout=180)
    print(args,r.returncode)
    if r.returncode:print(Path(g.name).read_text()[-1500:]);r.check_returncode()
    return time.perf_counter()-start
if __name__=='__main__':
    data={}
    data['derive']=invoke([sys.executable,'derive.py'],'derive.log')
    for stem in sys.argv[1:] or ['trial','cal']:
        flags=['clang++','-std=c++20','-O3','-march=native','-Rpass=loop-vectorize',stem+'.cpp','-o',stem+'.exe']
        data[stem]=invoke(flags,stem+'.build',stem+'.remarks')
        asm=sp.check_output(['llvm-objdump','-d','--demangle','--no-show-raw-insn',stem+'.exe']).decode()
        blocks=re.split(r'(?m)(?=^[a-f0-9]+ <.*>:$)',asm)
        hot=[x for x in blocks if re.search(r'(evaluate<\d+, \d+, false>|selectBatch\(|micro<|bench<)',x.split('\n')[0])]
        print('code sections',len(hot))
        Path(stem+'.asm').write_text(''.join(hot) if hot else asm)
        data[stem+'_hash']=digest(stem+'.exe')
        data[stem+'_bytes']=Path(stem+'.exe').stat().st_size
    if 'trial' in data:
        data['check']=invoke(['trial.exe','check'],'traces.csv')
    print(data)
    Path('build.json').write_text(json.dumps(data,indent=2))
