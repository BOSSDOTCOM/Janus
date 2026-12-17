"""Synthesize a sufficient witness and a minimum demand predicate for finite qsearch."""
import itertools as it
from pathlib import Path
def interior(a,b):
    dx,dy=b%8-a%8,b//8-a//8
    n=max(abs(dx),abs(dy))
    if not n or min(abs(dx),abs(dy)) not in (0,n):return ()
    return range(a+(dx+8*dy)//n,b,(dx+8*dy)//n)
def safe(k,d):
    # Relax everything except k, the moving pawn and one hypothetical enemy slider.
    # Removal can newly expose the king only for one of these segments.
    bad=set()
    for t in range(64):
        ray=interior(k,t)
        for s in ray:
            if s+d!=t and s+d not in ray:bad.add(s)
    return sum(1<<s for s in range(8,56) if s!=k and s not in bad)
m=[[safe(k,d) for k in range(64)] for d in (8,-8)]
# Consumers for a confirmed nonterminal. C=checked, H=horizon, B=static>=beta.
# Synthesize DNF covers for evaluation and tactical cursor opening. Stalemate
# overrides both results and must be established before returning.
cases=list(it.product((0,1),repeat=3))
def cover(want):
    cubes=[]
    for pat in it.product((-1,0,1),repeat=3):
        items={x for x in cases if all(i<0 or i==a for a,i in zip(x,pat))}
        if items and items<=want:
            terms=[('!' if i==0 else '')+c for i,c in zip(pat,'chb') if i>=0]
            cubes.append((items,'('+'&&'.join(terms)+')',len(terms)))
    fits=[]
    for n in range(1,4):
        for parts in it.combinations(cubes,n):
            if set.union(*(p[0] for p in parts))==want:
                fits.append((sum(x[2] for x in parts),n,'||'.join(x[1] for x in parts)))
    return min(fits)[2]
ev=cover({x for x in cases if x[1] or not x[0]})
cursor=cover({x for x in cases if not x[1] and (x[0] or not x[2])})
assert 'b' not in ev
out=Path(__file__).resolve().parents[1]/'E6/bench/derived.h'
out.write_text('// Emitted by axiom/demand.py\nnamespace derived {\nconstexpr unsigned long long safe[2][64]={\n'+
    ',\n'.join('{'+','.join(hex(t)+'ULL' for t in row)+'}' for row in m)+'};\n'+
    'constexpr bool eval(bool c,bool h){return '+ev+';}\n'+
    'constexpr bool open(bool c,bool h,bool b){return '+cursor+';}\n}\n')
print('eval',ev,'open',cursor,'safe source bits',sum(t.bit_count() for row in m for t in row))
