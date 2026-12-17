"""Semantic lineage. Independently check new assignments with exact placement and preserved prefixes."""
from core import *
from sample17 import arms
from prefix import key as sym
def main():
 ids=set();prefix=set();roots=set();past=set();players=set();families=defaultdict(set)
 summary={};earlier={}
 for folder,L in [(loc/'books',[p.stem for p in sorted((loc/'books').glob('*.json'))]),(base/'E12',['openings','clockbook']),(home,'train dev test rep'.split()),(root14,'pilot main second'.split()),(here/'data',sorted(p.stem for p in (here/'data').glob('*.json')))]:
    for a in L:
        for z in json.load(open(folder/(a+'.json')))['records_selected']:
            ids.add(z['game']);prefix.add(tuple(z['moves'][:6]));roots.add(sym(chess.Board(z['fen'])));players.update(z.get('players',[]))
            b=chess.Board()
            for j,u in enumerate(z['moves'][:-1]):
                b.push_uci(u)
                if j>=9:past.add(sym(b))
 for a,(mo,n) in arms.items():
    source=read17('books/'+a+'.json')
    assert source['month']==mo and len(source['records_selected'])==n
    hits=0
    for z in source['records_selected']:
        p=z['moves'];g=z['game'];pre=tuple(p[:6])
        assert g not in ids and pre not in prefix and not players.intersection(z['players'])
        ids.add(g);prefix.add(pre);players.update(z['players']);families[z['family']].add(a)
        b=chess.Board();path=set()
        for j,u in enumerate(p):
            b.push_uci(u)
            if j>=9:
                code=sym(b)
                assert code not in roots
                if j+1!=len(p):path.add(code)
        assert code not in past and b.fen()==z['fen'] and b.is_valid() and not b.is_game_over(claim_draw=True)
        hits+=bool(path.intersection(past))
        past.update(path);roots.add(code)
    summary[a]=[mo,n,len(source['rejected']),hits]
 z=dict(samples=summary,firstTwo=len(families),shared=sum(len(v)>1 for v in families.values()))
 print(z)
 put('split.json',z)
if __name__=='__main__':main()
