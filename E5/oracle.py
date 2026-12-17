"""Reconstruct the independent E5 reference files from CC0 game mainlines."""
import sys
import random
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'E4/chess/chess-1.11.2'))
import chess
if not __debug__ or chess.__version__!='1.11.2':
    raise RuntimeError("Enable assertions and use the E4 python-chess archive")
STRATA = 'opening crowded closed open tactical quiet sparse check'.split()


def normalized(b):
    return ' '.join(b.fen().split()[:4])


def classify(b,ply):
    if ply<12: return None
    if b.is_check(): return 'check'
    if ply<18: return 'opening'
    n = b.occupied.bit_count()
    if n>=29: return 'crowded'
    if n<=10: return 'sparse'
    blocked = ((b.pawns & b.occupied_co[chess.WHITE])<<8) & b.pawns & b.occupied_co[chess.BLACK]
    if blocked.bit_count()>=3: return 'closed'
    if not blocked and sum(not (b.pawns & file) for file in chess.BB_FILES)>=3: return 'open'
    caps = sum(1 for _ in b.generate_legal_captures())
    if caps>=3: return 'tactical'
    if not caps: return 'quiet'
    return None


def roots():
    games, seen, paths, counts = set(),set(),set(),Counter()
    for line in Path('games.txt').read_text(encoding='ascii').splitlines():
        split,category,key,ply,path = line.split('|')
        assert key not in games and path not in paths
        assert split==('dev','test')[int(key,16)%2]
        games.add(key)
        paths.add(path)
        counts[split,category]+=1
        b=chess.Board()
        position=None
        for i,uci in enumerate(path.split(),1):
            m=chess.Move.from_uci(uci)
            assert m in b.legal_moves
            b.push(m)
            if i==int(ply):
                assert classify(b,i)==category and b.is_valid() and not b.is_game_over()
                assert normalized(b) not in seen
                seen.add(normalized(b))
                position=b.fen(en_passant='fen')
        assert position
        yield split,category,key[:16],position
    assert len(games)==192 and all(counts[s,c]==12 for s in ('dev','test') for c in STRATA)
    made=0
    for seed in range(514780,515780):
        r=random.Random(seed)
        b=chess.Board()
        for _ in range(r.randint(12,80)):
            if b.is_game_over():break
            b.push(r.choice(sorted(b.legal_moves,key=lambda m:m.uci())))
        if b.is_game_over() or normalized(b) in seen:continue
        seen.add(normalized(b))
        yield 'shift','random',str(seed),b.fen(en_passant='fen')
        made+=1
        if made==24:break
    assert made==24
    for tag,fen in {
        'castleW':'r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 20',
        'castleB':'r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 20',
        'crossCheck':'4k3/8/8/8/8/5r2/8/R3K2R w KQ - 0 20',
        'ep':'4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 16',
        'epPin':'4k3/8/8/r4pPK/8/8/8/8 w - f6 0 18',
        'epBlack':'4k3/8/8/8/1pP5/8/8/4K3 b - c3 0 16',
        'promoteW':'1r2k3/P7/8/8/8/8/8/4K3 w - - 0 45',
        'promoteB':'4k3/8/8/8/8/8/7p/4K1R1 b - - 0 52',
        'extraQueen':'4k3/4r3/7q/8/2B5/1Q6/2Q5/4K3 w - - 0 40',
        'doubleCheck':'4r2k/8/8/8/1b6/8/8/R3K3 w Q - 0 25',
        'mate':'7k/6Q1/5K2/8/8/8/8/8 b - - 0 54',
        'stalemate':'7k/5Q2/6K1/8/8/8/8/8 b - - 0 54',
    }.items():
        b=chess.Board(fen)
        assert b.is_valid(), (tag,b.status())
        assert b.is_checkmate()==(tag=='mate')
        assert b.is_stalemate()==(tag=='stalemate')
        if tag.startswith('ep'):assert b.has_legal_en_passant()==(tag!='epPin')
        if tag.startswith('promote'):assert sum(bool(m.promotion) for m in b.legal_moves)==8
        yield 'fixture','special',tag,fen


def emit_roots():
    rows=list(roots())
    assert len({r[2] for r in rows})==len(rows)
    Path('roots.txt').write_bytes(''.join('|'.join(row)+'\n' for row in rows).encode('ascii'))
    print('roots',Counter(r[0] for r in rows),flush=True)
    return rows


VALUE = (0,100,320,330,500,900,0)


def move_key(m):
    return m.from_square*512 + m.to_square*8 + (m.promotion-1 if m.promotion else 0)


def observations(b):
    out=[0]*6
    for col,side in enumerate([chess.WHITE,chess.BLACK]):
        own=b.occupied_co[side]
        for sq in chess.scan_forward(own & (b.bishops|b.rooks|b.queens)):
            hits=b.attacks_mask(sq)
            out[col]+=hits.bit_count()
            out[2+col]+=(hits & ~own).bit_count()
            out[4+col]+=(hits & b.occupied_co[not side]).bit_count()
    return out


def static(b,stats):
    material = sum(VALUE[p]*(len(b.pieces(p,b.turn))-len(b.pieces(p,not b.turn)))
                   for p in range(1,6))
    return material + (stats[0]-stats[1])*(1 if b.turn else -1)


def record(b,store):
    # Full raw state equality for oracle record reuse. Search visits still count.
    fen=b.fen(en_passant='fen')
    if fen not in store:
        store[fen]=(tuple(sorted(b.legal_moves,key=move_key)),observations(b),b.is_check())
    return store[fen]


def mixed(b,store):
    moves,*_=record(b,store)
    size=1
    for i,m in enumerate(moves):
        b.push(m)
        replies,*_=record(b,store)
        size+=1
        if i<2:
            for reply in replies:
                b.push(reply)
                record(b,store)
                size+=1
                b.pop()
        b.pop()
    return size


def tactical(b,store,depth,alpha,beta):
    nodes=cuts=evals=0
    def visit(left,lo,hi):
        nonlocal nodes,cuts,evals
        nodes+=1
        legal,stats,check=record(b,store)
        if not legal:return -30000+(depth-left) if check else 0
        if left==0:
            evals+=1
            return static(b,stats)
        best=-32000
        if not check:
            evals+=1
            best=static(b,stats)
            if best>=hi:
                cuts+=1
                return best
        def priority(m):
            victim=chess.PAWN if b.is_en_passant(m) else b.piece_type_at(m.to_square)
            return -VALUE[victim or 0]-VALUE[m.promotion or 0],move_key(m)
        eligible=(m for m in legal if check or m.promotion or b.is_capture(m))
        for m in sorted(eligible,key=priority):
            lo=max(lo,best)
            b.push(m)
            value=-visit(left-1,-hi,-lo)
            b.pop()
            best=max(best,value)
            if best>=hi:
                cuts+=1
                break
        return best
    score=visit(depth,alpha,beta)
    return score,nodes,cuts,evals


def explicit(b,depth,ply=0):
    # No pruning, move sorting, reference cache or windows in this control.
    moves=list(b.legal_moves)
    if not moves:return -30000+ply if b.is_check() else 0
    if not depth:return static(b,observations(b))
    options=[] if b.is_check() else [static(b,observations(b))]
    for m in moves:
        if b.is_check() or b.is_capture(m) or m.promotion:
            b.push(m)
            options.append(-explicit(b,depth-1,ply+1))
            b.pop()
    return max(options)


def generate():
    store={}
    out=[]
    mixed_counts=Counter()
    visits=Counter()
    for split,category,key,fen in emit_roots():
        b=chess.Board(fen)
        mixed_counts[split]+=mixed(b,store)
        assert b.fen(en_passant='fen')==fen
        short,full,narrow=[tactical(b,store,*params)
                           for params in [(2,-32000,32000),(4,-32000,32000),(4,-1,0)]]
        assert b.fen(en_passant='fen')==fen
        assert explicit(b,2)==short[0], key
        if split=='fixture':assert explicit(b,4)==full[0], key
        x,v=narrow[0],full[0]
        assert v<=x<=-1 or 0<=x<=v, (key,x,v)
        for trial,data in enumerate((short,full,narrow)):
            visits[split,trial]+=data[1]
            out.append(' '.join(map(str,data)))
    Path('qexpected.txt').write_bytes(('\n'.join(out)+'\n').encode('ascii'))
    with open('positions.txt','w',encoding='ascii',newline='\n') as f:
        for fen,(moves,stats,check) in store.items():
            print(fen,','.join(sorted(m.uci() for m in moves)),','.join(map(str,stats)),int(check),
                  sep='|',file=f)
    print('mixed positions including repeats',dict(mixed_counts))
    print('tactical visits by split and schedule',dict(visits))
    print('distinct FENs',len(store),'qexpected lines',len(out))


if __name__=='__main__':
    generate()
