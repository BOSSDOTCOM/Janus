"""Deterministic root population, including optional 3.14 CC0 acquisition."""
from pathlib import Path
from hashlib import sha256
import re
import sys
from collections import Counter

sys.dont_write_bytecode=True
E5=Path(__file__).resolve().parents[2]/"E5"
sys.path.insert(0,str(E5))
from oracle import chess, STRATA, classify, normalized

if not __debug__:raise RuntimeError("Use assertions")
URL='https://database.lichess.org/standard/lichess_db_standard_rated_2013-02.pgn.zst'
SHA='52b92cf57630326f7597cbeb0c6a0fcfd267faca92d68f055acbf609243b25d8'


def hashed(s):
    return sha256(s.encode('ascii')).hexdigest()


def prior():
    ids, paths, seen=set(),set(),set()
    for line in (E5/'games.txt').read_text().splitlines():
        _,_,key,_,path=line.split('|')
        ids.add(key)
        paths.add(path)
    for line in (E5/'transfer/heldout.txt').read_text().splitlines():
        key,path=line.split('|')
        ids.add(key)
        paths.add(path)
    assert len(ids)==len(paths)==200
    for line in (E5/'roots.txt').read_text().splitlines():
        seen.add(normalized(chess.Board(line.split('|')[-1])))
    for line in (E5/'transfer/sequence.txt').read_text().splitlines():
        seen.add(normalized(chess.Board(line.split(' ',2)[-1])))
    return ids,paths,seen


def positions(path):
    b=chess.Board()
    for ply,uci in enumerate(path.split()):
        if not b.is_game_over():
            yield ply,b.copy(stack=False)
        b.push_uci(uci)


def acquire():
    from compression.zstd import ZstdFile
    from io import BytesIO
    from urllib.request import urlopen, Request
    from games import analyze
    with urlopen(Request(URL,headers={'Range':'bytes=0-262143'}),timeout=30) as f:
        data=f.read(262144)
    assert sha256(data).hexdigest()==SHA
    chunks=[]
    with ZstdFile(BytesIO(data)) as f:
        try:
            while block:=f.read1(131072):chunks.append(block)
        except EOFError:
            pass
    records=b''.join(chunks).split(b'[Event ')[1:-1]
    assert len(records)==1558
    ids,paths,seen=prior()
    pool={}
    for rec in records:
        text=rec.decode('utf8')
        site=re.search(r'^\[Site "https?://lichess.org/([a-zA-Z0-9]{8})"\]',text,re.M)
        if not site or '[FEN ' in text or '[Variant ' in text:continue
        old=hashed("E5|"+site[1])
        if old in ids:continue
        key=hashed("E6|"+site[1])
        assert key not in pool
        pool[key]=old,text
    chosen,checked={},{}
    for category in ['closed','open','sparse','quiet','crowded','tactical','check','opening','natural']:
        natural=category=='natural'
        arm='natural' if natural else 'test'
        group=chosen[category]=[]
        for key in sorted(pool):
            if int(key,16)%2!=int(not natural):continue
            old,text=pool[key]
            if old in ids:continue
            if key not in checked:
                game=analyze(text)
                checked[key]=None if not game else (game[0],list(positions(game[0])))
            if checked[key] is None:continue
            path,boards=checked[key]
            if path in paths:continue
            for ply,board in sorted(boards,key=lambda pair:hashed(f"{key}|{pair[0]}")):
                if not natural and classify(board,ply)!=category:continue
                pos=normalized(board)
                if pos in seen:continue
                seen.add(pos)
                paths.add(path)
                ids.add(old)
                group.append(f'{arm}|{category}|{key}|{old}|{ply}|{path}')
                break
            if len(group)==(32 if natural else 12):break
        assert len(group)==(32 if natural else 12),category
    print('game IDs',len(pool),'inspected',len(checked),'parse rejects',sum(v is None for v in checked.values()))
    Path('sample.txt').write_bytes(''.join(line+'\n' for c in STRATA+['natural'] for line in chosen[c]).encode())


STRESS={
  'mate':'k7/1Q6/2K5/8/8/8/8/8 b - - 0 32',
  'stalemate':'k7/2Q5/1K6/8/8/8/8/8 b - - 0 31',
  'oneQuiet':'k7/3Q4/2K5/8/8/8/8/8 b - - 0 31',
  'oneEvasion':'7k/8/5K2/8/8/8/8/7R b - - 0 31',
  'mateInOne':'k7/8/2K5/1Q6/8/8/8/8 w - - 0 31',
  'promoW':'2r3k1/1P6/8/8/8/8/8/4K3 w - - 0 50',
  'promoB':'4k3/8/8/8/8/8/6p1/2K2R2 b - - 0 50',
  'epPin':'6k1/8/8/r4pPK/8/8/8/8 w - f6 0 35',
  'epBoth':'6k1/8/8/2PpP3/8/8/8/6K1 w - d6 0 35',
  'pin':'3r3k/8/8/8/3R1q2/8/8/3K4 w - - 0 24',
  'doubleCheck':'4r1k1/8/8/8/1b6/8/5N2/R3K2R w KQ - 0 20',
  'castle':'r3k2r/pp4pp/8/8/8/8/PP4PP/R3K2R w KQkq - 0 18',
  'chain':'3r2k1/3r4/8/3p4/2P1P3/8/3R4/3R2K1 w - - 0 22',
  'exchange':'3r2k1/1b6/2p5/3p4/2P1P3/5B2/8/3R2K1 w - - 0 22',
  'many':'7k/6pp/8/2Q5/R4Q2/2B5/8/1K1R4 w - - 0 44',
  'crowded':'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1',
}


def collect():
    ids,paths,seen=prior()
    roots=[line for line in (E5/'roots.txt').read_text().splitlines() if line.startswith('dev|')]
    counts=Counter()
    for line in Path('sample.txt').read_text().splitlines():
        arm,cat,key,old,ply,path=line.split('|')
        assert old not in ids and path not in paths
        assert arm==('natural','test')[int(key,16)%2]
        ids.add(old)
        paths.add(path)
        valid=dict(positions(path))
        b=valid[int(ply)]
        assert b.is_valid() and normalized(b) not in seen
        assert cat==('natural' if arm=='natural' else classify(b,int(ply)))
        counts[arm,cat]+=1
        seen.add(normalized(b))
        roots.append('|'.join((arm,cat,key[:16],b.fen(en_passant='fen'))))
    assert counts['natural','natural']==32 and all(counts['test',s]==12 for s in STRATA)
    for key,fen in STRESS.items():
        b=chess.Board(fen)
        assert b.is_valid() and normalized(b) not in seen,(key,b.status())
        seen.add(normalized(b))
        assert b.is_checkmate()==(key=='mate') and b.is_stalemate()==(key=='stalemate'),key
        if key.startswith('one'):assert b.legal_moves.count()==1,key
        if key.startswith('promo'):assert sum(bool(m.promotion) for m in b.legal_moves)==8
        if key=='epPin':assert b.has_pseudo_legal_en_passant() and not b.has_legal_en_passant()
        if key=='epBoth':assert len(list(b.generate_legal_ep()))==2
        if key=='many':assert b.legal_moves.count()>=60
        if key=='doubleCheck':assert len(b.checkers())==2
        roots.append(f'stress|stress|{key}|{fen}')
    assert len(roots)==len({line.split('|')[2] for line in roots})==240
    Path('roots.txt').write_bytes(('\n'.join(roots)+'\n').encode('ascii'))
    print('roots',Counter(x.split('|')[0] for x in roots))


if __name__=='__main__':
    if '--acquire' in sys.argv:acquire()
    collect()
