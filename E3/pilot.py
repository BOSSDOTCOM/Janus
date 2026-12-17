import json,subprocess as sp,tempfile,hashlib,re,platform,sys,io,csv,statistics as st
from pathlib import Path
assert __debug__
out=Path(sys.argv[1])
out.mkdir(exist_ok=True)
d=json.loads(Path('primary.json').read_bytes())['F']
assert d['classes']==[i%256 for i in range(512)]
data=bytes(d['y'])+b''.join(map(bytes,d['exact']))+bytes(d['decode'][z] for row in d['update'] for z in row)
cmd=['clang++','-std=c++20','-O3','-march=native','pilot.cpp']
print(platform.platform(),*cmd,sp.check_output(['clang++','--version']).decode())
with tempfile.TemporaryDirectory() as t:
    exe=Path(t)/'p.exe'
    sp.run(cmd+['-o',exe],check=True)
    asm=sp.check_output(cmd+['-masm=intel','-S','-o','-']).decode()
    loops=re.findall(r'^(?:arithmetic|packed|manual|exact|predict):.*?^\s*\.seh_endproc',asm,re.S|re.M)
    print('extracted',len(loops))
    (out/'kernels.s').write_text('\n'.join(loops) if len(loops)==5 else asm)
    for p in (Path('pilot.cpp'),Path('primary.json'),exe):
        print(p.name,hashlib.sha256(p.read_bytes()).hexdigest())
    print('data',hashlib.sha256(data).hexdigest())
    run=sp.run([exe],input=data,capture_output=True,timeout=60,check=True)
    print(run.stderr.decode())
    (out/'native.csv').write_bytes(run.stdout)
rows=list(csv.DictReader(io.StringIO(run.stdout.decode())))
for mix in ['uniform','contact','quiet']:
    a=[r for r in rows if r['mix']==mix]
    print(mix,'manual, exact',a[0]['manual_holds'],a[0]['exact_holds'])
    def times(k):return [int(r['ns']) for r in a if r['kernel']==k]
    for k in ['arithmetic','packed','manual','exact','predict']:
        z=times(k)
        print(k,round(st.median(z)/262144,3),end=' ')
        for base in ['arithmetic','packed']:
            q=[v/w for v,w in zip(z,times(base))]
            print(base,*(round(f(q),3) for f in [min,st.median,max]),sum(i<1 for i in q),end=' ')
        print()
