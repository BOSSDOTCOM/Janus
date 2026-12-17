"""From E5/transfer. --acquire requires Python 3.14. Offline generation uses 3.12."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path('..').resolve()))
from oracle import chess,mixed
old=[s.strip().split('|') for s in open('../games.txt')]
ids={p[2] for p in old};paths={p[4] for p in old}
if '--acquire' in sys.argv:
    from games import read_games,analyze
    pool=read_games()
    with open('heldout.txt','w') as f:
        count=0
        for k in sorted(pool,reverse=True):
            if k in ids:continue
            rec=analyze(pool[k])
            if not rec:continue
            path=rec[0]
            if not 32<=len(path.split())<=112 or path in paths:continue
            paths.add(path)
            print(k,path,sep='|',file=f)
            count+=1
            if count==8:break
    assert count==8
else:
    store={}
    with open('sequence.txt','w') as f:
        for g,row in enumerate(open('heldout.txt')):
            k,path=row.strip().split('|')
            assert k not in ids and path not in paths
            ids.add(k);paths.add(path)
            b=chess.Board()
            for u in path.split():
                x=b.fen(en_passant='fen')
                n=mixed(b,store)
                print(g,n,x,file=f)
                b.push_uci(u)
            print(g,len(path.split()),len(store))
        assert g==7
    with open('positions.txt','w',encoding='ascii',newline='\n') as f:
        for fen,(moves,stats,check) in store.items():
            print(fen,','.join(sorted(m.uci() for m in moves)),','.join(map(str,stats)),int(check),sep='|',file=f)
