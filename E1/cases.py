"""Regenerate E1 traces from the pinned public Stockfish benchmark inputs."""
import hashlib, sys, urllib.request
from pathlib import Path
import chess
assert chess.__version__ == '1.11.2'
rev = '84eda064146c63fa3b75464ad423d6bffce4d659'
if len(sys.argv)>1:
    import subprocess
    src=subprocess.check_output(['git','-C',sys.argv[1],'show',rev+':src/benchmark.cpp'])
else:
    src=urllib.request.urlopen(f'https://raw.githubusercontent.com/official-stockfish/Stockfish/{rev}/src/benchmark.cpp',timeout=20).read()
lines=src.decode().split(' Defaults = {')[1].split('};')[0].splitlines()
roots=[line.split('"')[1] for line in lines if '"' in line and 'setoption' not in line][:32]
assert len(roots)==32
special={
 'pawn_capture':('4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1','e4d5'),
 'ep':('4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2','e5d6'),
 'promotion':('4k3/P7/8/8/8/8/8/4K3 w - - 0 1','a7a8q'),
 'capture_promotion':('1r2k3/P7/8/8/8/8/8/4K3 w - - 0 1','a7b8n'),
 'nonpawn':('4k3/8/8/3p4/2B5/8/2P5/4K3 w - - 0 1','c4d5'),
 'cross':('4k3/8/8/8/8/8/PP6/3K4 w - - 0 1','d1e1'),
 'same_half':('4k3/8/8/8/8/8/PP6/4K3 w - - 0 1','e1f1'),
 'castle':('4k3/8/8/8/8/8/PP6/4K2R w K - 0 1','e1g1')}
# Give every isolated edit an additional pawn partner.

for k in ['pawn_capture','ep']:
    s,m=special[k]
    special[k]=(s.replace('/8/4K3 w','/2P5/4K3 w'),m)
for k in ['promotion','capture_promotion']:
    s,m=special[k]
    special[k]=(s.replace('/8/4K3 w','/1P6/4K3 w'),m)

rows=[]
def state(b):
    return [*(int(b.pieces(chess.PAWN,c))>>8 for c in chess.COLORS),
            *(chess.square_file(b.king(c)) for c in chess.COLORS)]
def walk(b,label,depth,forced=None):
    before=b.fen(en_passant='fen')
    children=[] if depth==2 or b.is_game_over() else sorted(m.uci() for m in b.legal_moves)[:8]
    if forced: children=[] if forced=='stop' else [forced]
    rows.append([label,depth,int(not children),*state(b),before,','.join(m.uci() for m in b.move_stack) or '-'])
    for u in children:
        b.push_uci(u)
        walk(b,label,depth+1,'stop' if forced else None)
        b.pop()
        assert b.fen(en_passant='fen')==before
seen={}
for i,s in enumerate(roots,1):
    fen,_,moves=s.partition(' moves ')
    board=chess.Board(fen)
    for m in moves.split(): board.push_uci(m)
    key=' '.join(board.fen().split()[:4])
    if key in seen: print('duplicate',seen[key],i)
    seen[key]=i
    walk(board,str(i),0)
for tag,(fen,u) in special.items():
    b=chess.Board(fen)
    assert b.is_valid() and b.parse_uci(u) in b.legal_moves
    walk(b,tag,0,u)
buf=''.join(' '.join(map(str,row))+'\n' for row in rows).encode()
Path('traces.txt').write_bytes(buf)
print('chess',chess.__version__,'source',hashlib.sha256(src).hexdigest(),'roots',len(seen),'nodes',len(rows),'trace',hashlib.sha256(buf).hexdigest())
