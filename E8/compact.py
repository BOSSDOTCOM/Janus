"""Opt-in portability experiment. No held-out timing."""
import csv,hashlib,subprocess as sp,statistics as st,sys,time
from pathlib import Path
assert __debug__
def summarize():
    for i in (0,1):
        for kind in ('AA','AB'):
            raw=list(csv.DictReader(open(f'compact{i}.csv')))
            a,b=[],[]
            for r in range(4):
                z=[x for x in raw if x['kind']==kind and int(x['round'])==r]
                assert ''.join(x['label'] for x in z) in ('ABBA','BAAB')
                for label,t in zip('AB',(a,b)):t.append(sum(int(x['ns']) for x in z if x['label']==label)/2e6)
            saves=[100*(1-y/x) for x,y in zip(a,b)]
            print(i,kind,st.median(a),st.median(b),st.median(saves),st.median(map(abs,saves)))
if '--run' in sys.argv:
    sys.path.insert(0,'../engine')
    from guarded import generate,out
    generate()
    (out/'compact.h').write_text((out/'search.h').read_text().replace('namespace janus::full','namespace janus::compact'))
    by={}
    for r in csv.DictReader(open('raw/learn4.csv')):
        by.setdefault(r['game'],{})[r['method']]=r
    preflight=''.join(f"{g} {int(m['0']['value'])%(1<<32)} {m['0']['n']} {m['15']['n']} {m['0']['key']} {m['15']['key']}\n" for g,m in by.items())
    for i,flags in enumerate([[],['-falign-functions=64','-falign-loops=32']]):
        start=time.perf_counter()
        exe=out/f'compact{i}.exe'
        sp.run(['clang++','-std=c++20','-O3','-march=native','-I../engine',*flags,'compact.cpp','-o',exe],check=True)
        print(i,'build',time.perf_counter()-start,'seconds',exe.stat().st_size,hashlib.sha256(exe.read_bytes()).hexdigest(),flush=True)
        with open(f'compact{i}.csv','xb') as f:sp.run([exe],stdout=f,input=preflight.encode(),check=True,timeout=90)
summarize()
