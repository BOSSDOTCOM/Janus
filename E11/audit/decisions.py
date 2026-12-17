"""Independent move legality and endpoint checks using archived non-native chess code."""
from pathlib import Path
import sys,time,csv
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'E9/checks'))
import deep as ref
chess=ref.chess
ref.deadline=time.process_time()+240
def fold(s,b):
 for token in s.split():b.push_uci(token)
 return b
def end(b,path,d,ev):
 board=b.copy()
 for p,x in enumerate(path):
  assert not ref.draw(board)
  m=chess.Move(x>>9,x//8%64,(x%8)+1 if x%8 else None)
  assert board.is_legal(m)
  assert p<d or board.is_check() or m.promotion or board.is_capture(m)
  board.push(m)
 n=len(path)
 assert n<=d+1
 if not any(board.legal_moves):v=n-30000 if board.is_check() else 0
 elif ref.draw(board):v=0
 else:
  assert n==d+1 or n==d and not board.is_check()
  v=ref.evaluate(board,int(ev==1))
 return (-1)**n*v
def verify(folder):
 print('arm,tag,game,depth,rows,lines,chosen,score,independent_visits')
 for arm in ['test','replica']:
  games=[l.split('|') for l in (root/'E11/data'/(arm+'.txt')).read_text().splitlines()]
  for tag,d,n,e in [('4',4,16,0),('5',5,24,0),('6',6,48,0),('7',7,4,0),('cap',6,8,0),('alt',6,8,1),('ray',6,8,2)]:
   z={}
   for r in csv.DictReader(open(Path(folder)/(arm+tag+'.csv'))):
    assert (int(r['d']),int(r['ev']),int(r['q']))==(d,e,1)
    z.setdefault(r['game'],[]).append(r)
   assert len(z)==n
   for i,(_,key,fen,moves) in enumerate(games[:n]):
    b=fold(moves,chess.Board())
    assert b.fen(en_passant='fen')==fen
    rows=z.pop(key)
    v,={int(x['value']) for x in rows}
    chosen,={int(x['key']) for x in rows}
    lines={tuple(map(int,x['pv'].strip('.').split('.'))) for x in rows}
    for line in lines:assert line[0]==chosen and end(b,line,d,e)==v
    visits=0
    if tag=='4' and i<3 or tag=='5' and i<1 or tag=='6' and len(list(b.legal_moves))<=3:
     visits=ref.verify(b,d,v,{chosen})
    print(arm,tag,key,d,len(rows),len(lines),chosen,v,visits,sep=',',flush=True)
if __name__=='__main__':verify(sys.argv[1] if len(sys.argv)>1 else 'raw')
