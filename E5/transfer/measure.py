from pathlib import Path
from hashlib import sha256
import time,subprocess as sp,datetime,sys
def invoke(argv,fn):
    start=time.perf_counter()
    with open(fn,'wb') as o,open(fn+'.log','wb') as g:
        sp.run(argv,stdout=o,stderr=g,check=True,timeout=120)
    print(fn,time.perf_counter()-start)
assert not Path('timed.csv').exists()
invoke('clang++ -std=c++20 -O3 -march=native game.cpp -o game.exe'.split(),'compiler.txt')
invoke(['game.exe','check'],'validate.txt')
invoke([sys.executable,'verify_edges.py'],'edges.log')
def manifest(files):
    return '\n'.join(sha256(Path(p).read_bytes()).hexdigest()+' '+p for p in files)
Path('follow.freeze').write_text(datetime.datetime.now().astimezone().isoformat()+'\n'+manifest('../Continuation.md Order.md ../core.h ../metrics.h ../traverse.h ../plans.h game.cpp game.exe heldout.txt sequence.txt positions.txt population.py verify_edges.py measure.py'.split()))
invoke(['game.exe','time'],'timed.csv')
