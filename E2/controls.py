"""Ray controls after freeze. Independent of learner. Probes refer to individual bits."""
from functools import cache
from itertools import groupby
from collections import defaultdict
import json
from verify import expert, edit

def split_check(summary):
    @cache
    def best(pool):
        if len({summary[z] for z in pool})==1:
            return 0,0
        options=[]
        for i in range(8):
            a=frozenset(x for x in pool if x>>i&1)
            if a and a!=pool:
                u,p=best(a)
                v,q=best(pool-a)
                options.append((len(pool)+u+v,1+max(p,q)))
        return min(options)
    buckets=defaultdict(set)
    for x,s in enumerate(summary):
        for i in range(8):
            buckets[s,i].add(edit(x,i))
    costs=[best(frozenset(g)) for g in buckets.values()]
    return sum(a for a,b in costs),max(b for a,b in costs)

for task in 'AB':
    b=task=='B'
    k=7+int(b)
    with open(task+'.plans') as f:plans=json.load(f)
    with open(task+'.json') as f:m=json.load(f)
    with open(task+'.audit') as f:cells=json.load(f)['cells']
    expected={}
    bit_reads=repairs=0
    for x,y in enumerate(m['y']):
        assert expert(x,b)==y
        for i in range(8):
            z=edit(x,i)
            # Full-state competitor with independent source, edit and bit-scan.
            after=expert(x^(1<<i),b)
            assert after==m['y'][z]
            # From-scratch bit probe competitor stops at first hit.
            answer=255
            for j in range(k):
                bit_reads+=1
                if z>>j&1:
                    answer=(2**(j+1)-1)+256*b
                    break
            assert answer==after
            expected.setdefault((y,i),set()).add(after)
            if y!=after: repairs+=1
    assert {(v,i):set(l) for v,i,l in cells}==expected
    print(task,'recompute probes',bit_reads,'changed',repairs,'cells',len(expected))
    assert sum(v in l and len(l)>1 for (v,i),l in expected.items())==0
    for p in plans['policies']:
        record=next(r for r in plans['records'] if r[0]==p['label'])
        assert split_check(p['summary'])==tuple(record[3:5])
        print('optimal probes for fixed summary',record[:5])
    # Contrast checking immediate omission with learned parity projection.
    for i,(x,z) in m['edges'].items():
        assert x^z==1<<int(i) and expert(x,b)!=expert(z,b)
    assert len(m['edges'])==k
    for a,z,u,v,i in m['cegis']:
        assert expert(a,b)!=expert(z,b) and u^v==1<<i and expert(u,b)!=expert(v,b)
    assert split_check(m['y'])==((494,7) if b else (480,6))
print('PASS')
