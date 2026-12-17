"""Independent finite-model falsification and concrete chess counterexamples."""
import itertools as it,sys
sys.path.insert(0,'../E4/chess/chess-1.11.2')
import chess
def apply(b,w):
 for who,(s,t) in zip([1,2,1],w):
  if s not in b or b[s][0]!=who or (t in b and b[t][0]==b[s][0]):return None
  b[t]=b.pop(s)
 return b
joint=0
# First moves fix the owners. Any source overlapping an opposing source is impossible.
for r in it.product(range(6),repeat=6):
 s,x,t,y,u,z=r
 if s==u or t in [s,u] or s==x or t==y or u==z:continue
 w=[(s,x),(t,y),(u,z)]
 for other in it.product(range(3),repeat=len(set(r)-{s,t,u})):
  b={s:(1,s),u:(1,u),t:(2,t)}
  b.update({k:(c,k) for k,c in zip(sorted(set(r)-set(b)),other) if c})
  a=apply(b.copy(),w);c=apply(b.copy(),w[::-1])
  if a is None or c is None:continue
  joint+=1
  assert (x!=y and z!=y)==(a==c)==(len(set(r))==6)
print('independent numbered joint states',joint)
def path(fen,seq):
 b=chess.Board(fen);assert b.is_valid()
 for u in seq.split():b.push_uci(u)
 return b
fen='1r2k3/8/8/8/8/4K3/7n/R6R w - - 0 1'
a=path(fen,'a1b1 b8b1 h1h2');b=path(fen,'h1h2 b8b1 a1b1')
assert a.halfmove_clock==b.halfmove_clock==0 and a.board_fen()!=b.board_fen()
print('bad swap',a.fen(),b.fen())
for pawn in ['a2a4','a2a3']:
 a=path(chess.STARTING_FEN,pawn+' g8f6 g1f3')
 b=path(chess.STARTING_FEN,'g1f3 g8f6 '+pawn)
 assert a.board_fen()==b.board_fen() and a.halfmove_clock!=b.halfmove_clock
 assert set(a.legal_moves)==set(b.legal_moves)
 print('equivalence',a.fen(en_passant='fen'),b.fen(en_passant='fen'))
b=path(chess.STARTING_FEN,'e2e4 a7a6 e4e5 d7d5')
a=b.copy();a.ep_square=None
assert set(b.legal_moves)-set(a.legal_moves)=={chess.Move.from_uci('e5d6')}
print('live EP',b.fen())
f='3r3k/8/8/8/8/8/8/4K3 b - - 0 1'
z=[path(f,'d8d7 e1f1 d7d8 f1'+k+' d8a8 '+k+'d1 a8d8') for k in ('e1','e2')]
assert z[0].fen()==z[1].fen()
for b in z:b.push_uci('d1e1')
assert [b.is_repetition(3) for b in z]==[True,False]
print('same FEN, draw depends on history')
# Compare sparse quotient encoding against an independent decoder.
def decode(root,code):
 val=int.from_bytes(bytes.fromhex(code),'little')
 m=(val&32767)|(((val>>16)&65535)<<15)|(((val>>95)&1)<<31)
 out={s:x for i,(s,x) in enumerate(sorted(root.piece_map().items())) if m>>i&1}
 for i in range(5):
  v=(val>>(32+10*i))&1023
  if v!=1023:
   k,t=divmod(v,64);assert t not in out
   out[t]=chess.Piece(k%6+1,k<6)
 return out,(val>>82)&8191
if __name__=='__main__' and len(sys.argv)>1:
 from pathlib import Path
 n=0
 for r in Path(sys.argv[1]).read_text().splitlines():
  start,path0,p,d,code=r.split('|');b=path(start,path0);r0=chess.Board(start)
  pieces,m=decode(r0,code)
  assert pieces==b.piece_map()
  ctx,x=divmod(m,256);rights,h=divmod(x,16)
  assert [(i,j) for i in range(1,7) for j in range(1,8-i)][ctx]==(int(p),int(d))
  assert h==(b.halfmove_clock if b.ep_square is None else 7+b.ep_square%8)
  assert rights==sum(1<<i for i,k in enumerate('KQkq') if k in b.castling_xfen())
  n+=1
 assert n
 print('decoded by python-chess',n)
