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
for a in ('test','replica','stress'):
    register(j/f'E9/data/{a}.txt',json.loads((j/f'E9/data/{a}.json').read_text()))
for row in (j/'E4/chess/walks.tsv').read_text().splitlines()[1:]:
    roots.add(key(chess.Board(row.split('\t')[2])))
print('direct prior ledger',len(ids),len(paths),len(roots))
assert len(ids)==len(paths)==5115 and len(roots)==6914
for a in ('test','replica','stress'):
    register(j/f'E10/data/{a}.txt',json.loads((j/f'E10/data/{a}.json').read_text()))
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
dev+=[collect(j/f'E9/data/{a}.txt') for a in ('test','replica','stress')]
dev+=[collect(j/f'E10/data/{a}.txt') for a in ('test','replica','stress')]
devRoots=set().union(*(r for r,h,c in dev))
devEarlier=set().union(*(h for r,h,c in dev))
print('E8 development, E9 and E10 unique roots, earlier states',len(devRoots),len(devEarlier))
games={}
for arm in ('test','replica'):
    r,h,c=collect(here/f'{arm}.txt')
    m=json.loads((here/f'{arm}.json').read_text())
    for a,(pr,ph) in games.items():
        print(a,arm,'shared earlier states',len(h&ph),'earlier roots now on path',len(pr&h),'new roots on earlier paths',len(r&ph))
    games[arm]=(r,h)
    for i,k in c:
        full,d=m['games'][i]
        assert k not in roots and full not in ids and d not in paths
        roots.add(k);ids.add(full);paths.add(d)
    print(arm,'overlap with dev + training, roots',len(r&devRoots),'roots in earlier histories',len(r&devEarlier),'root states from development in earlier histories',len(devRoots&h),'shared earlier states',len(h&devEarlier))
    print('root IDs in earlier histories',','.join(i for i,k in c if k in devEarlier))
print('PASS direct ledger, normalized root and game exclusions')
