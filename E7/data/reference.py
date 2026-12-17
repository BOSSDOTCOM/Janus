"""Independent E7 exact scores and all tied root moves, no bounds or table."""
import sys
from pathlib import Path
from collections import Counter
from hashlib import sha256
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'E4/chess/chess-1.11.2'))
import chess

if not __debug__ or chess.__version__!='1.11.2':raise RuntimeError("Use archived chess and assertions")

VALUE=(0,100,320,330,500,900,0)


def evaluate(board,config):
    net=0
    for sq,piece in board.piece_map().items():
        f,r=sq%8,sq//8
        pt=piece.piece_type
        v=VALUE[pt]
        if pt in (3,4,5):
            v+=len(board.attacks(sq))
        if config and pt==1:
            v+=8*(r if piece.color else 7-r)
        if config and pt in (2,3):
            v+=4*(min(f,7-f)+min(r,7-r))
        net+=v if piece.color==board.turn else -v
    return net


def key(move):
    p=move.promotion-1 if move.promotion else 0
    return (move.from_square*64+move.to_square)*8+p


def exact(b,d,q,config,ply=0):
    moves=list(b.legal_moves)
    if not moves:return (ply-30000 if b.is_check() else 0),[]
    if b.halfmove_clock>=100 or b.is_insufficient_material() or b.is_repetition(3):return 0,[]
    if d==q==0:return evaluate(b,config),[]
    candidates={}
    if d==0 and not b.is_check():
        candidates[None]=evaluate(b,config)
        moves=[m for m in moves if b.is_capture(m) or m.promotion]
    for move in moves:
        b.push(move)
        child,_=exact(b,d-1 if d else 0,q if d else q-1,config,ply+1)
        b.pop()
        candidates[key(move)]=-child
    value=max(candidates.values())
    return value,sorted(k for k,v in candidates.items() if k is not None and v==value)


def cases():
    train=(HERE/'train.txt').read_text().splitlines()
    for d,n in [(1,32),(2,8)]:
        for i,line in enumerate(train[:n]):
            _,_,fen,h=line.split('|')
            b=chess.Board()
            for u in h.split():b.push_uci(u)
            assert b.fen(en_passant='fen')==fen
            yield f'train{d}-{i}',chess.STARTING_FEN,h,d,1,(i+d+i//8)%2
    # Fixtures exercise the draw conventions and tactical edges.
    rep='4k1n1/8/8/8/8/8/8/R3K1N1 w - - 0 1'
    cycle='g1f3 g8f6 f3g1 f6g8'
    twice=cycle+' '+cycle
    yield 'third',rep,twice,1,1,0
    yield 'fresh',rep[:-3]+'8 5','',1,1,0
    yield 'different',rep,'g1h3 g8h6 h3g1 h6g8 '+cycle,1,1,1
    yield 'second',rep,cycle,2,1,0
    yield 'onebefore',rep,twice.rsplit(' ',1)[0],1,1,0
    yield 'clock100',rep[:-3]+'100 80','',1,1,0
    yield 'clock99',rep[:-3]+'99 80','',1,1,0
    yield 'clock98',rep[:-3]+'98 80','',2,1,1
    yield 'epghost',chess.STARTING_FEN,'e2e4 '+('g8f6 g1f3 f6g8 f3g1 '*2).strip(),1,1,1
    yield 'eplive','4k1n1/8/8/3pP3/8/8/8/R3K1N1 w - d6 0 2',twice,1,1,1
    yield 'epfake','4k1n1/8/8/r4pPK/8/8/8/R5N1 w - f6 0 2',twice.replace('f6','h6'),1,1,1
    yield 'norights','4k1n1/8/8/8/8/8/8/4K1NR w K - 0 1','h1h2 g8f6 h2h1 f6g8 '+cycle,1,1,0
    for tag,fen,d in [
        ('mate100','k7/1Q6/2K5/8/8/8/8/8 b - - 100 70',1),
        ('stale','k7/2Q5/1K6/8/8/8/8/8 b - - 0 31',1),
        ('mate99','k7/8/2K5/1Q6/8/8/8/8 w - - 99 90',1),
        ('bishop','k7/8/2K5/1B6/8/8/8/8 w - - 0 31',1),
        ('samebishops','k7/8/2K5/1B6/8/8/8/5b2 w - - 0 31',1),
        ('knights','4k1n1/8/8/8/8/8/8/4K1N1 w - - 0 1',1),
        ('onequiet','k7/3Q4/2K5/8/8/8/8/8 b - - 0 31',3),
        ('oneevade','7k/8/5K2/8/8/8/8/7R b - - 0 31',3),
        ('pawn','8/7k/8/8/8/8/1P6/K7 w - - 0 56',3),
        ('promow','2r3k1/1P6/8/8/8/8/8/4K3 w - - 0 50',2),
        ('promob','4k3/8/8/8/8/8/6p1/2K2R2 b - - 0 50',2),
        ('ep','6k1/8/8/2PpP3/8/8/8/6K1 w - d6 0 35',2),
        ('double','4r1k1/8/8/8/1b6/8/5N2/R3K2R w KQ - 0 20',2),
        ('castles','r3k2r/pp4pp/8/8/8/8/PP4PP/R3K2R w KQkq - 0 18',2),
    ]:
        yield tag,fen,'',d,1,1


def generate():
    rows=[]
    values={}
    count=Counter()
    for tag,fen,h,d,q,c in cases():
        b=chess.Board(fen)
        assert b.is_valid(),tag
        for u in h.split():b.push_uci(u)
        assert b.is_valid(),tag
        before=b.fen(en_passant='fen'),list(b.move_stack)
        v,moves=exact(b,d,q,c)
        assert before==(b.fen(en_passant='fen'),list(b.move_stack))
        assert bool(moves)==(not (b.is_game_over() or b.is_repetition(3) or b.halfmove_clock>=100))
        count[d,c]+=1
        rows.append(f'{fen}|{h}|{d}|{q}|{c}|{v}|'+ ' '.join(map(str,moves)))
        values[tag]=v,moves
    for tag in 'third different epghost epfake clock100 stale bishop samebishops'.split():
        assert values[tag]==(0,[]),(tag,values[tag])
    for tag in 'eplive norights knights'.split():assert values[tag][1]
    assert values['fresh'][0]>0 and values['onebefore'][0]==0
    assert values['mate100']==(-30000,[]) and values['mate99'][0]==29999
    data=('\n'.join(rows)+'\n').encode('ascii')
    out=HERE/'reference.txt'
    if out.exists():assert out.read_bytes()==data
    else:out.write_bytes(data)
    print('cases',len(rows),'counts by d,c',count,'sha256',sha256(data).hexdigest())


if __name__=='__main__':generate()

