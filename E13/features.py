"""Independent reference. Row for one side, in own rank coordinates."""
from common import *
names='material rays advance central developed knight bishopPair centrePawns doubled isolated passer rookFile flank exposed gaps lanes attacks heavy'.split()
def side(b,c):
 pieces=[set(b.pieces(k,c)) for k in range(1,7)]
 pawn,kn,bp,ro,qu,king=pieces
 k=b.king(c);file=lambda s:s%8
 rank=lambda s:s//8 if c else 7-s//8
 edge=lambda x:min(x,7-x)
 zone=int(chess.BB_KING_ATTACKS[k])
 val=sum(w*len(x) for w,x in zip([100,320,330,500,900],pieces))
 ray=sum(len(b.attacks(s)) for s in bp|ro|qu)
 adv=sum(map(rank,pawn))
 central=sum(edge(file(s))+edge(rank(s)) for s in kn|bp)
 dev=sum(rank(s)>0 for s in kn|bp)
 mob=sum((b.attacks_mask(s)&~b.occupied_co[c]).bit_count() for s in kn)
 cp=sum(file(s) in [3,4] and 2<=rank(s)<=4 for s in pawn)
 files={file(s) for s in pawn}
 enemy=b.pieces(chess.PAWN,not c)
 iso=sum(not any(abs(file(s)-f)==1 for f in files) for s in pawn)
 passed=sum(max(0,rank(s)-1)**2 for s in pawn if not any(abs(file(t)-file(s))<=1 and rank(t)>rank(s) for t in enemy))
 rf=sum(file(s) not in files for s in ro)
 flank=sum(rank(s)-1 for s in pawn if edge(file(s))==0)
 exposed=int(2<file(k)<5)+int(rank(k)>0)
 gap=3-sum(abs(file(s)-max(1,min(6,file(k))))<=1 and rank(s)==rank(k)+1 for s in pawn)
 lanes=len(b.attacks(k)) # replace king with queen just for ray count
 clone=b.copy(stack=False);clone.set_piece_at(k,chess.Piece(chess.QUEEN,c))
 lanes=len(clone.attacks(k))
 attacks=sum(bool(b.attacks_mask(s)&zone) for j in [2,3,4,5] for s in b.pieces(j,not c))
 heavy=min(4,len(b.pieces(4,not c))+2*len(b.pieces(5,not c)))
 return [val,ray,adv,central,dev,mob,int(len(bp)>=2),cp,len(pawn)-len(files),iso,passed,rf,flank,exposed,gap,lanes,attacks,heavy]
def both(b,c):return [side(b,c),side(b,not c)]
def contributions(pair,w,terms):
 def one(row):
    return [x*y for x,y in zip(w,row+[row[i]*row[j] for i,j in terms])]
 return [a-b for a,b in zip(*map(one,pair))]
def predict(pair,m):
 return max(-26000,min(26000,sum(contributions(pair,m['w'],m['terms']))))
