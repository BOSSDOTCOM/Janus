"""Independent native edge audit. No benchmark data consumed."""
import sys,collections
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path('../E4/chess/chess-1.11.2').resolve()))
import chess
assert chess.__version__=='1.11.2' and __debug__
seen=set()
counts=collections.Counter()
for row in open('edges.txt'):
    if row in seen:continue
    seen.add(row)
    p,u,z=row.rstrip().split('|')
    b=chess.Board(p)
    m=chess.Move.from_uci(u)
    assert b.is_legal(m),(p,u)
    counts['ep']+=b.is_en_passant(m)
    counts['castle']+=b.is_castling(m)
    counts['promote']+=bool(m.promotion)
    counts['capture']+=b.is_capture(m)
    b.push(m)
    assert z==b.fen(en_passant='fen'),(p,u,z,b.fen(en_passant='fen'))
    b.pop()
    assert b.fen(en_passant='fen')==p
print('distinct edges',len(seen),counts)
assert len(seen)>20000 and min(counts.values())>0
