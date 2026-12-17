"""Derive a small implementation portfolio from the archived machine, no elapsed times."""
import json,itertools,sys,time
from pathlib import Path
t=time.perf_counter()
d=json.loads(Path('../E3/primary.json').read_bytes())['F']
assert d['classes']==list(range(256))*2
def tab(a):return '{'+','.join(tab(v) if isinstance(v,(list,tuple)) else str(int(v)) for v in a)+'}'
def field(name,a,typ='uint8_t'):
    z=a; sizes=''
    while isinstance(z,(list,tuple)):
        sizes+=f'[{len(z)}]'
        z=z[0]
    return f'alignas(64) static constexpr {typ} {name}{sizes} = {tab(a)};\n'
s=field('full',d['y'])+field('small',d['y'][:128])+field('skip',d['exact'])
s+=field('forward',[[d['decode'][v] for v in row] for row in d['update']])
# Broadcast of a changed far cell to other copies uses an ordinary assignment.
# Infer which edits never affect F by checking universal equality.
s+=field('static_hold',[all(row[e] for row in d['exact']) for e in range(18)])
# Discover cofactor partitions for every four-coordinate index. The lowering can
# address a nibble directly only for contiguous low 4 bits. Record alternatives.
part=[]
for bits in itertools.combinations(range(9),4):
    rest=[i for i in range(9) if i not in bits]
    def dep(j,l):return sum(((j>>k)&1)<<v for k,v in enumerate(l))
    funcs=[tuple(d['y'][dep(u,bits)|dep(v,rest)] for u in range(16)) for v in range(32)]
    classes=list(dict.fromkeys(funcs))
    part.append([bits,len(classes)])
    if bits==(0,1,2,3):
        groups=[classes.index(f) for f in funcs]
        rows=classes
s+=field('rowid',groups)+field('lut',rows)
# Synthesize direct packed transformations for g near-cell pairs per lookup.
for g in (1,2,3):
    s+=field(f'group{g}',[[sum(row[v>>(4*i)&15]<<(2*i) for i in range(g)) for v in range(16**g)] for row in rows])
# Try a sum of two identical functions of disjoint 2-bit inputs.
# Exhaust 3^4 possibilities per row. Then derive a GF(2) program common
# to all rows, annihilating coefficients always zero or always one.
solutions=[]
for row in rows:
    f=next(f for f in itertools.product(range(3),repeat=4)
           if all(row[j]==f[j&3]+f[j>>2] for j in range(16)))
    assert max(f)<=1
    coeff=list(f)
    for bit in (1,2):
        for a in range(4):
            if a&bit:coeff[a]^=coeff[a^bit]
    solutions.append(coeff)
terms=[]
for i,expr in enumerate(['mask','lo','hi','(lo&hi)']):
    c=[solutions[j][i] for j in groups]
    if any(c):
        if min(c)==0:
            s+=field(f'coef{i}',[-v&((1<<64)-1) for v in c],'uint64_t').replace('18446744073709551615','UINT64_MAX')
            expr=f'({expr}&coef{i}[t])'
        terms.append(expr)
s+='inline uint64_t derived(uint64_t n,unsigned t){constexpr uint64_t mask=0x5555555555555555ull;auto lo=n&mask,hi=(n>>1)&mask;auto v='+'^'.join(terms)+'; return (v&0x1111111111111111ull)+((v>>2)&0x1111111111111111ull);}\n'
Path('derived.h').write_text(s)
Path('discovery.json').write_text(json.dumps(dict(cofactors=part,rows=rows,residual=groups,coeff=solutions,terms=terms)))
print('partition counts',sorted(set(i for _,i in part)),'low rows',len(rows),'terms',terms,'header bytes',len(s),'generation s',time.perf_counter()-t)
