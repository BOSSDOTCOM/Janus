"""Post-hoc standalone value check on one small strict training witness."""
import csv
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path('../data').resolve()))
from reference import chess,key,exact
sample='0e585bcedd22cf5c'
with open('decisions.csv') as f:
    site=next(r for r in csv.DictReader(f) if r['id']==sample)
with open('replies.csv') as f:
    actual={int(r['key']):int(r['exact']) for r in csv.DictReader(f) if r['id']==sample}
with open('../data/train.txt') as f:
    hist=next(r[3] for r in csv.reader(f,delimiter='|') if r[1]==sample)
b=chess.Board()
for move in hist.split():b.push_uci(move)
root=next(m for m in b.legal_moves if key(m)==int(site['child']))
print('root',b.fen(),'play',root)
b.push(root)
found={}
for m in b.legal_moves:
    b.push(m)
    val=-exact(b,2,1,0,2)[0]
    found[key(m)]=val
    print(m,key(m),val)
    b.pop()
assert actual==found
print(len(found),'exact replies verified')
