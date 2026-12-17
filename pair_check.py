"""Janus Phase 1. Finite geometry audit only. Python 3, no dependencies."""
from itertools import combinations, product
from math import comb

def slot(a, b):
    # a, b are (file, rank offset from rank two, relative color).
    (f, r, c), (g, s, d) = sorted((a, b))
    if f != g:
        return 480 + f*144 + (2*r+c)*12 + (2*s+d)
    return 60*f + 4*(comb(s, 2)+r) + 2*c+d

def old(p):
    f, r, c = p
    return f+8*r+48*c

def audit(width):
    rows, packed = {}, set()
    for p, q in combinations(product(range(8), range(6), range(2)), 2):
        if p[:2] == q[:2] or abs(p[0]-q[0]) > width:
            continue
        lo, hi = sorted((old(p), old(q)))
        k = comb(hi, 2)+lo
        assert k not in rows and k+59808 < 65536
        rows[k] = (p,q)
        if width == 1:
            packed.add(slot(p,q))
    if width == 1:
        assert packed == set(range(1488)) and len(rows) == len(packed)
    for x, y, z in product(range(2), repeat=3):
        def orient(p):
            f,r,c = p
            return (7-f if x else f, 5-r if y else r, c^z)
        images = {tuple(sorted((orient(p),orient(q)))) for p,q in rows.values()}
        assert images == set(rows.values())
    # Maximize qualifying unordered pairs in the occupancy relaxation
    # with at most 16 pawns. State = total used, last width file counts.
    dp = {(0, (0,)*width): (0, ())}
    for _ in range(8):
        nxt = {}
        for (n, tail), (v, path) in dp.items():
            for a in range(min(6,16-n)+1):
                key = (n+a, (tail+(a,))[-width:])
                cand = v+comb(a,2)+a*sum(tail), path+(a,)
                nxt[key] = max(nxt.get(key, (-1, ())), cand)
        dp = nxt
    print(width, len(rows), (4560-len(rows))*1024, max(dp.values()))

if __name__ == "__main__":
    for width in (1,2):
        audit(width)
