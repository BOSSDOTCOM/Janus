"""Independent check of E6 pawn certificates. Does not import synthesis or timing code."""
from pathlib import Path
import re,sys
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'E4/chess/chess-1.11.2'))
import chess
assert __debug__ and chess.__version__=='1.11.2'
masks=[int(t,16) for t in re.findall(r'0x([0-9a-f]+)ULL',(root/'E6/bench/derived.h').read_text())]
assert len(masks)==128
# Independent rank/file geometry, rejecting potentially uncovered lines on
# diagonals or ranks only if a square beyond the pawn actually exists.
rejected=[]
for c in range(2):
    for k in range(64):
        for s in range(8,56):
            t=s+(-8 if c else 8)
            if k in (s,t):continue
            dx=abs(k%8-s%8);dy=abs(k//8-s//8)
            dangerous=(dy==0 or dx==dy) and s%8 not in (0,7)
            valid=bool(masks[64*c+k]>>s&1)
            assert valid!=dangerous
            if dangerous:rejected.append((k,s))
print('geometry checked, excluded potential pin cases',len(rejected))
# Concrete counterexamples to omitted assumptions on the same file/diagonal.
for fen,m in [('7k/8/8/8/8/8/KP5r/8 w - - 0 1','b2b3'),
              ('7k/8/8/8/8/2b5/1P6/K7 w - - 0 1','b2b3'),
              ('7k/8/8/8/8/8/r6P/K7 w - - 0 1','h2h3')]:
    b=chess.Board(fen)
    assert b.is_valid() and b.is_pseudo_legal(chess.Move.from_uci(m)) and not b.is_legal(chess.Move.from_uci(m))
for name in ['corpus','replica/corpus']:
    files=root/'E6'/name
    trace=iter((files/'trace.txt').read_text().splitlines())
    count=Counter()
    for row in (files/'roots.txt').read_text().splitlines():
        for depth in [2,4,4]:
            b=chess.Board(row.split('|')[-1])
            for _ in range(int(next(trace).split()[1])):
                key,ply,*rest=map(int,next(trace).split())
                if ply:
                    while len(b.move_stack)>=ply:b.pop()
                    m=chess.Move(key//512,(key//8)%64,1+key%8 if key%8 else None)
                    assert b.is_legal(m)
                    b.push(m)
                count['visits']+=1
                if b.is_check():continue
                c=int(not b.turn)
                mask=masks[c*64+b.king(b.turn)]
                for s in chess.scan_forward(mask&b.pawns&b.occupied_co[b.turn]):
                    t=s+(-8 if c else 8)
                    if b.piece_at(t):continue
                    m=chess.Move(s,t,chess.QUEEN if t//8 in (0,7) else None)
                    assert b.is_legal(m),(b.fen(),m)
                    count['certified moves']+=1
                    count['promotions']+=bool(m.promotion)
    assert next(trace,None) is None
    print(name,count)
