"""Independent transfer oracle. Post-run schema correction. See Transfer_results.md."""
import json
from collections import Counter
from functools import cache
from itertools import combinations
from pathlib import Path

base = Path(__file__).resolve().parent
X, I = range(128), range(7)
def load(ext):
    return json.loads((base / ('T.'+ext)).read_bytes())

# Each of four raw blocks is an XOR translation of a 32-entry instrument.
q = [x % 32 ^ (0, 7, 28, 27)[x // 32] for x in X]
y = [2 if v == 31 else int(v in {7, 15, 23, 28, 29, 30}) for v in q]
assert load('input') == y and Counter(y) == {0:100, 1:24, 2:4}
flips = [1 << i for i in I]
radii = [[m for m in X if m.bit_count() <= k] for k in range(3)]
signatures = [[tuple(y[x ^ m] for m in masks) for x in X] for masks in radii]
assert [len(set(s)) for s in signatures] == [3, 24, 32]
assert all((q[x] == q[z]) == (signatures[2][x] == signatures[2][z]) for x,z in combinations(X,2))
if __name__ == '__main__' and '--pre' in __import__('sys').argv:
    print('Transfer oracle fixed. Input verified.')
    raise SystemExit

obj = load('json')
assert obj['n'] == 7 and obj['y'] == y
cls, dec, upd, guards = [obj[k] for k in ('classes','decode','update','guards')]
assert len(cls) == 128 and set(cls) == set(range(32))
assert len(dec) == len(upd) == len(guards) == 32
assert all(len(row) == 7 for row in upd+guards)
assert len(set(zip(q,cls))) == 32
assert sorted(obj['essential']) == list(I)
basis = obj['basis']
assert len(basis) == 5 and all(b in X for b in basis)
p = [tuple((x & b).bit_count() % 2 for b in basis) for x in X]
assert len(set(p)) == len(set(zip(p,q))) == 32
unchanged = 0
for x in X:
    assert dec[cls[x]] == y[x]
    for i,m in enumerate(flips):
        assert upd[cls[x]][i] == cls[x ^ m]
        assert guards[cls[x]][i] == (y[x] == y[x ^ m])
        unchanged += y[x] == y[x ^ m]
assert unchanged == 600
depths = set()
for x,z,word in obj['witnesses']:
    assert x in X and z in X and all(i in I for i in word)
    shortest = next(k for k,s in enumerate(signatures) if s[x] != s[z])
    assert len(word) == shortest
    depths.add(shortest)
    for i in word:
        x ^= flips[i]
        z ^= flips[i]
    assert y[x] != y[z]
assert {1,2} <= depths
print('All 128 states, 8128 pairs, 896 transitions, guards, projection, essentials and witnesses passed.')


def check_policy(policy, record):
    label, bits, size, reads, worst, nodes, _ = record
    summary, roots = policy['summary'], policy['roots']
    assert len(summary) == 128 and set(summary) == set(range(size))
    assert len(roots) == size and all(len(row)==7 for row in roots)
    assert bits == (size-1).bit_length()
    assert len(set(zip(summary,y))) == size

    # Unordered post-edit cases. A decision costs one read per remaining case.
    @cache
    def optimal(cases):
        if len({summary[z] for z in cases}) == 1:
            return (0,0)
        choices = []
        for m in flips:
            ones = frozenset(z for z in cases if z & m)
            if ones and ones != cases:
                a,b = optimal(ones), optimal(cases-ones)
                choices.append((len(cases)+a[0]+b[0],1+max(a[1],b[1])))
        return min(choices)

    distinct = set()
    def size_of(tree):
        if type(tree) is int:
            assert tree in range(size)
            return 0
        distinct.add(str(tree))
        j,l,r = tree
        assert j in I
        return 1 + size_of(l) + size_of(r)

    count = cost = height = 0
    for state,row in enumerate(roots):
        for i,tree in enumerate(row):
            count += size_of(tree)
            cases = frozenset(x ^ flips[i] for x in X if summary[x] == state)
            lengths = []
            for z in cases:
                t,d = tree,0
                while type(t) is not int:
                    t = t[1 + ((z >> t[0]) & 1)]
                    d += 1
                assert t == summary[z]
                lengths.append(d)
            pair = sum(lengths), max(lengths)
            assert pair == optimal(cases), (label,state,i,pair,optimal(cases))
            cost += pair[0]
            height = max(height,pair[1])
    count = len(distinct)
    assert (cost,height,count) == (reads,worst,nodes), (label,cost,height,count,record)
    print(label, size, cost, height, count)
    return cost == 0 and size == 32


plans = load('plans')
records = {r[0]: r for r in plans['records']}
policies = plans['policies']
assert len(records) == len(plans['records']) >= len(policies) > 0
assert set(records) >= {p['label'] for p in policies}
results = [check_policy(p, records[p['label']]) for p in policies]
assert any(results)
print('All submitted policy trees and conditional optima passed.')
for i in I:
    u,v = obj['edges'][str(i)]
    assert u ^ v == flips[i] and y[u] != y[v]

# Also verify every evaluated summary's size and best costs independently
# from the exported trees, using raw truth-table signatures.
summaries = {f'depth{k}': s for k,s in enumerate(signatures)}
summaries.update({f'mask{m}': [(y[x],x & m) for x in X] for m in range(1,128)})
assert set(summaries) == set(records)
for pol in policies:
    label = pol['label']
    assert len(set(zip(summaries[label],pol['summary']))) == records[label][2]

def verify_record(s, record):
    label,bits,size,cost,height,_,_ = record
    groups = {}
    for x in X:
        groups.setdefault(s[x],set()).add(x)
    assert len(groups) == size and bits == (size-1).bit_length()

    @cache
    def opt(group):
        if len({s[z] for z in group}) == 1:
            return (0,0)
        best = (10**9,10**9)
        for m in flips:
            lo = frozenset(z for z in group if not z & m)
            if not lo or lo == group:
                continue
            a,b = opt(lo),opt(group - lo)
            best = min(best,(len(group)+a[0]+b[0],1+max(a[1],b[1])))
        return best

    scores = [opt(frozenset(x^m for x in group)) for group in groups.values() for m in flips]
    assert cost == sum(score[0] for score in scores) and height == max(score[1] for score in scores), label
    opt.cache_clear()

for label,s in summaries.items():
    verify_record(s,records[label])
points = {(r[1],r[3]) for r in records.values()}
frontier = {(b,c) for b,c in points if not any(d <= b and e <= c and (d,e) != (b,c) for d,e in points)}
assert frontier == {(records[p['label']][1],records[p['label']][3]) for p in policies}
print('All seven essential edges, all 130 summary dimensions and cost/depth pairs, and the bits vs. reads frontier passed.')
