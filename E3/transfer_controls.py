"""Post-freeze diagnostic controls. The frozen audit remains untouched."""
import transfer_check as t
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import json
for line in Path('Transfer.freeze').read_text().splitlines()[1:]:
    h,p=line.split()
    t.require(t.sha256(Path(p).read_bytes()).hexdigest().upper()==h,'hash',p)
print('PASS frozen hashes')
d=json.loads(Path('transfer.json').read_text())['T']
a=json.loads(Path('transfer_alloc.json').read_text())
def corrupt(name, f, data, container, k, v):
    original=container[k]
    container[k]=v
    try:
        with redirect_stdout(StringIO()): f(data)
    except ValueError as exc: print('Rejected',name,exc)
    else: raise RuntimeError(name)
    finally: container[k]=original
x=2
k=d['classes'][x]
corrupt('false hold',t.validate,d,d['cheap'][x],1,1)
corrupt('hidden preset write',t.validate,d,d['update'][k],4,k)
corrupt('status',t.validate,d,d['enabled'][k],7,0)
corrupt('merged presets',t.validate,d,d['classes'],x,d['classes'][x+64])
p=next(iter(a.values()))
corrupt('cost',t.check_alloc,a,p,'reads',p['reads']+1)
corrupt('wrong leaf',t.check_alloc,a,p['roots'][p['s'][x]],1,p['s'][x])
from itertools import product
pairs,seen,counts=t.distinguish()
first=None
def witness(x,z,seq):
    for e in seq:
        a,x=t.F[x][e]
        b,z=t.F[z][e]
        if a!=b or t.Y[x]!=t.Y[z]: return True
    return False
for x,z in pairs:
    if (x,z) in seen and t.Y[x]==t.Y[z] and all(not witness(x,z,s) for s in product(t.E,repeat=3)):
        first=next(s for s in product(t.E,repeat=4) if witness(x,z,s))
        break
print('Shortest length-four witness',x,z,first)
for raw in (x,z):
    print('start',raw,t.Y[raw])
    for e in first:
        ok,raw=t.F[raw][e]
        print(e,ok,raw,t.Y[raw])
