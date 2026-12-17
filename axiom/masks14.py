"""Minimum positive broadcast bit-count synthesis for a fixed unary integer map."""
from itertools import combinations_with_replacement
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]/'E14'
def solve(y):
 target=set(y)
 log=[]
 for n in range(1,7):
    if 1<<n<len(target):
        log.append([n,'insufficient subset count'])
        continue
    # positive integer weights, each used, so none exceeds the maximum target
    for j,w in enumerate(combinations_with_replacement(range(1,max(target)+1),n)):
        if sum(w)<max(y) or w[0]>min(target-{0}):continue
        codes={0:0}
        for i,a in enumerate(w):
            for s,c in list(codes.items()):codes.setdefault(s+a,c|(1<<i))
        if target<=codes.keys():
            masks=[sum(1<<k for k,v in enumerate(y) if codes[v]>>i&1) for i in range(n)]
            assert all(v==sum(a*((b>>k)&1) for a,b in zip(w,masks)) for k,v in enumerate(y))
            return dict(target=y,weights=w,masks=masks,log=log,examined=j+1)
    log.append([n,'exhausted'])
if __name__=='__main__':
 r=solve([5*(min(f,7-f)+min(k,7-k))+18*(k>0) for k in range(8) for f in range(8)])
 (root/'plan.json').write_bytes(json.dumps(r,indent=1).encode())
 (root/'masks.inc').write_bytes(('return '+'+'.join(f'{w}*std::popcount(x&{hex(m)}ULL)' for w,m in zip(r['weights'],r['masks']))+';\n').encode())
