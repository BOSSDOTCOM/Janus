"""Evidence propagation model, independent of native search. Python 3.12, assertions enabled."""
from itertools import product,combinations
from collections import Counter
assert __debug__
INF=3
windows=list(combinations(range(-2,3),2))
stats=Counter()
def reduce_values(leaves):
    # Index one is the root. Negate after minimizing child scores.
    out=[0]*8+list(leaves)
    for i in range(7,0,-1):
        out[i]=-min(out[2*i],out[2*i+1])
    return out
def prove(values,store,i,a,b):
    """Meet overlapping evidence, close one side of the requested window or determine its interior."""
    assert a<b
    lo,hi=store[i]
    if lo==hi or hi<=a or lo>=b:
        stats['hit']+=1
        return lo,hi
    if i>=8:
        lo=hi=values[i]
        stats['leaves']+=1
    else:
        # Refine only if neither child is already sufficient. Tighten by earlier evidence.
        left,right=2*i,2*i+1
        a,b=max(a,lo),min(b,hi)
        for child in (left,right):
            l,h=prove(values,store,child,-b,-a)
            a=max(a,-h)
            if a>=b: break
        lo=max(lo,-store[left][1],-store[right][1])
        hi=min(hi,max(-store[left][0],-store[right][0]))
    assert lo<=values[i]<=hi
    store[i]=(lo,hi)
    return lo,hi
def replay(leaves):
    values=reduce_values(leaves)
    for alpha,beta in windows:
        store=[(-INF,INF)]*16
        prove(values,store,1,alpha,beta)
        # Independent possible-world check. Assign unseen leaves simultaneously to both extremes.
        # All leaf variables have the same parity and occur just once in this test.
        floors=reduce_values(l for l,u in store[8:])
        roofs=reduce_values(u for l,u in store[8:])
        for i in range(1,16):
            known=store[i]
            assert known==(min(floors[i],roofs[i]),max(floors[i],roofs[i]))
            if i<8 and known[0]==known[1]:
                # Recover one exact optimal line through child records.
                assert (-known[0],)*2 in store[2*i:2*i+2]
        l,h=store[1]
        if beta-alpha==1:
            stats['scouts']+=1
            stats['extra_exact']+=l==h
        for a,b in windows:
            stats['pairs']+=1
            updated=store.copy()
            low,high=prove(values,updated,1,a,b)
            assert l<=low<=values[1]<=high<=h
            assert high<=a or low>=b or low==high
            if low==high:
                assert (-low,)*2 in updated[2:4]
            if a==-2 and b==2:assert low==high
def counterexamples():
    # Returned scalar of a single fail-high under [0,1]. Unknown second move can raise the max.
    seen=set()
    for true in ([1,0],[1,2]):
        score=next(v for v in true if v>=1)
        seen.add((score,max(true)))
    assert seen=={(1,1),(1,2)}
    # With a prior lower-bound witness B and later fail-low ties A,B, A need not be exact.
    # A and B are MIN nodes. The order in each child is fixed for the retry.
    board=[[1,0],[1,2]]
    true=list(map(min,board))
    prior_lower=max(true)
    upper=[next(v for v in child if v<=prior_lower) for child in board]
    assert max(upper)==prior_lower and true[upper.index(max(upper))]<prior_lower
    # At depth one the terminal evaluation is zero. At depth two both signs can occur.
    assert {-min([x]) for x in [-1,1]}=={-1,1}
    print('Fail-high scalar 1 compatible with exact value 1 or 2')
    print('Witness trap, true values',true,'later upper scores',upper,'former witness index 1')
if __name__=='__main__':
    counterexamples()
    for leaves in product([-1,0,1],repeat=8):
        replay(leaves)
    print('PASS',3**8,'ordered binary trees of depth 3, query pairs',stats['pairs'],
          'first scouts',stats['scouts'],'provably exact',stats['extra_exact'],
          'cache exits',stats['hit'],'leaf queries',stats['leaves'])
