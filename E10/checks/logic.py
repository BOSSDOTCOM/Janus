"""Finite sanity checks and legal graph-history counterexamples, offline."""
import itertools as it
from pathlib import Path
import sys, math
assert __debug__
root=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(root/'E7/data'))
from reference import chess,exact,key
assert chess.__version__=='1.11.2'
assert Path(chess.__file__).resolve()==root/'E4/chess/chess-1.11.2/chess/__init__.py'

def history():
    first='3r3k/8/8/8/8/8/8/4K3 b - - 0 1'
    prefix=['d8d7','e1f1','d7d8']
    paths=['f1e1 d8a8 e1d1 a8d8','f1e2 d8a8 e2d1 a8d8']
    boards=[]
    for path in paths:
        b=chess.Board(first)
        for move in prefix+path.split():
            b.push_uci(move)
            assert not b.is_repetition(3)
        boards.append(b)
    assert boards[0].fen()==boards[1].fen()
    print('differing histories',first,'played',' '.join(prefix))
    print('paths',paths,'end at identical FEN',boards[0].fen())
    for d,q in [(1,0),(1,1),(0,1)]:
        result=[exact(b,d,q,0,4)[0] for b in boards]
        print('full',d,'q',q,'scores',result)
        assert result==[0,-514]
    for b in boards:b.push_uci('d1e1')
    assert [b.is_repetition(3) for b in boards]==[True,False]
    print('d1e1 repetition', [b.is_repetition(3) for b in boards])
    # Rights and effective EP. Same placements disagree on move availability.
    for fen,x,y,move in [
        ('4k3/8/8/8/8/8/8/4K2R w {} - 0 1','K','-','e1g1'),
        ('6k1/8/8/2PpP3/8/8/8/6K1 w - {} 0 35','d6','-','c5d6')]:
        a,b=[chess.Board(fen.format(z)) for z in (x,y)]
        assert a.is_valid() and b.is_valid() and a.board_fen()==b.board_fen()
        assert chess.Move.from_uci(move) in a.legal_moves and chess.Move.from_uci(move) not in b.legal_moves
        print('rights differ',move,x,y)
    # Distinct positions at fixed depth require at least ceil(log2 n) bits for one-to-one identity.
    current=chess.Board()
    counts=[]
    for depth in (1,2,3):
        def census(d):
            if d==0:
                yield tuple(current.fen(en_passant='legal').split()[:4])
                return
            for m in current.legal_moves:
                current.push(m)
                yield from census(d-1)
                current.pop()
        worlds=list(census(depth))
        n=len(set(worlds))
        counts.append(n)
        print('start ply',depth,'paths',len(worlds),'distinct legal identities',n,'bits',(n-1).bit_length())
    assert counts==[20,400,5362]
def geometry():
    ray=knight=promo=0
    records=set()
    for f in range(64):
        for t in range(64):
            x,y=abs(f%8-t%8),abs(f//8-t//8)
            if f!=t and (x*y==0 or x==y):
                ray+=1
                records.add((f,t,0))
            if x*y==2:
                knight+=1
                records.add((f,t,0))
            if f//8 in [1,6] and t//8 in [0,7] and y==1 and x<=1:
                for p in range(1,5):
                    promo+=1
                    records.add((f,t,p))
    assert len(records)==1968
    print('directed moves',ray,knight,promo,'unique',len(records),'bits',(len(records)-1).bit_length())
    # Every legal key in this over-approximation, with no board available.
    packed=set()
    for f,t,p in records:
        x=f*64+t if p==0 else 4096+32*f+4*(t%8)+p-1
        assert x<8192
        if x>=4096:
            source=(x-4096)//32
            got=(source,(x%32)//4+(56 if source//8==6 else 0),x%4+1)
        else:got=x//64,x%64,0
        assert got==(f,t,p)
        packed.add(x)
    assert len(packed)==len(records)
    print('independent 13-bit round trips',len(packed),'max',max(packed))
def clamp():
    # Depth-two binary minimax, results from one fixed perspective.
    checks=0
    for x in it.product(range(-2,3),repeat=4):
        v=max(min(x[:2]),min(x[2:]))
        for mask in range(128):
            def leaf(i):return 0 if mask>>i&1 else x[i]
            def child(i):return 0 if mask>>(4+i)&1 else min(leaf(2*i),leaf(2*i+1))
            w=0 if mask>>6 else max(child(0),child(1))
            assert min(v,0)<=w<=max(v,0)
            checks+=1
    print('adding zero terminals',checks,'hull checks')
    for step in (2,4,8,16,32,64,128,256):
        for x in range(-32000,32001):
            lower=(x//step)*step
            upper=-((-x)//step)*step
            assert lower<=x<=upper and upper-lower<=step
    print('directed rounding',8*64001,'integer checks')
if __name__=='__main__':
    history()
    geometry()
    clamp()
