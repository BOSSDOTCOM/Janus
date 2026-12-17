"""Independent direct ledger and deployment leakage diagnostic, no outcome data."""
from pathlib import Path
import json,sys,hashlib
from collections import Counter
assert __debug__
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
j=here.parents[1]
sys.path.insert(0,str(j/'E4/chess/chess-1.11.2'))
import chess
def rows(path):return [s.split('|') for s in path.read_text(encoding='ascii').splitlines()]
def key(b):
    return (b.board_fen(),b.turn,b.castling_rights,b.ep_square if b.has_legal_en_passant() else None)
ids=set();paths=set();roots=set()
def add(i,moves):
    ids.add(i)
    paths.add(hashlib.sha256(moves.encode('ascii')).hexdigest())
for a,b,i,p,path in rows(j/'E5/games.txt'):add(i,path)
for i,path in rows(j/'E5/transfer/heldout.txt'):add(i,path)
for row in rows(j/'E5/transfer/sequence.txt'):roots.add(key(chess.Board(row[0].split(' ',2)[-1])))
for row in rows(j/'E5/roots.txt'):roots.add(key(chess.Board(row[-1])))
for name in ['corpus','replica/corpus']:
    for row in rows(j/'E6'/name/'sample.txt'):add(row[3],row[-1])
    for row in rows(j/'E6'/name/'roots.txt'):roots.add(key(chess.Board(row[-1])))
for fen,path,*_ in rows(j/'E7/data/reference.txt'):
    b=chess.Board(fen)
    for u in path.split():b.push_uci(u)
    roots.add(key(b))
def register(prefix,m):
    for _,i,fen,path in rows(prefix):
        full,d=m['games'][i]
        ids.add(full);paths.add(d);roots.add(key(chess.Board(fen)))
for a,m in json.loads((j/'E7/data/source.json').read_text()).items():
    register(j/f'E7/data/{a}.txt',m)
for a in ('train','dev','test','replica','balanced','initial/test','initial/replica'):
    register(j/f'E8/data/{a}.txt',json.loads((j/f'E8/data/{a}.json').read_text()))
print('direct prior ledger',len(ids),len(paths),len(roots))
assert len(ids)==len(paths)==4539 and len(roots)==5139
def collect(path):
    r=set();h=set();c=[]
    for _,i,fen,prefix in rows(path):
        u=chess.Board()
        for move in prefix.split():
            h.add(key(u));u.push_uci(move)
        k=key(u)
        assert k==key(chess.Board(fen)) and k not in r
        r.add(k);c.append((i,k))
    return r,h,c
dev=[collect(j/f'E8/data/{a}.txt') for a in ('train','dev')]
devRoots=dev[0][0]|dev[1][0]
devEarlier=dev[0][1]|dev[1][1]
print('E8 dev + training unique roots, earlier states',len(devRoots),len(devEarlier))
for arm in ('test','replica','stress'):
    r,h,c=collect(here/f'{arm}.txt')
    m=json.loads((here/f'{arm}.json').read_text())
    for i,k in c:
        full,d=m['games'][i]
        assert k not in roots and full not in ids and d not in paths
        roots.add(k);ids.add(full);paths.add(d)
    print(arm,'overlap with dev + training, roots',len(r&devRoots),'roots in earlier histories',len(r&devEarlier),'root states from development in earlier histories',len(devRoots&h),'shared earlier states',len(h&devEarlier))
    print('root IDs in earlier histories',','.join(i for i,k in c if k in devEarlier))
print('PASS direct ledger, normalized root and game exclusions')
