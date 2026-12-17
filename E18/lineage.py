"""Check games, including every legal prefix. Compare exact symmetry tuples for all prospective roots."""
from prior18 import *
from prefix import key
from paths18 import concurrent
def replay(label):
 values=[]
 for z in book18(label):
    b=chess.Board();v=[]
    for i,u in enumerate(z['moves']):
        b.push_uci(u)
        if i>=9:v.append(key(b))
    assert b.is_valid() and not b.is_game_over(claim_draw=True) and b.fen()==z['fen'] and b.legal_moves.count()>=8
    assert z['family']==' '.join(z['moves'][:2]) and len(set(z['players']))==2
    assert z['material']==sum((len(b.pieces(i,True))-len(b.pieces(i,False)))*w for i,w in enumerate([0,1,3,3,5,9]) if i)
    g=int(z['game'][:4],16)
    assert len(z['moves'])==(10+2*(g%6) if label[0] in 'ms' else 12+g%55)
    values.append((v[-1],b''.join(hashlib.sha256(repr(t).encode()).digest()[:16] for t in v)))
 return values
def unique(ids,g):
 assert g not in ids;ids.add(g)
def main():
 s=rd('selection.json')
 labels=['m'+a for a in s['fits']]+['s'+a for a in s['long']]+['test','repeat']+s['fits']+['x'+a for a in s['long']]
 ids,roots,people,paths,past=prior18();exact=set();freq=Counter();eight=set();summ={};families=defaultdict(set)
 with concurrent.futures.ProcessPoolExecutor(4) as pool:
    for a,values in zip(labels,pool.map(replay,labels)):
        hits=0;book=book18(a)
        for z,(q,buf) in zip(book,values):
            unique(ids,z['game']);unique(exact,q)
            for p in z['players']:unique(people,p)
            p=z['moves'];u=tuple(p[:6]);assert u not in paths
            if a.startswith('x'):
                unique(eight,tuple(p[:8]));freq[u]+=1;assert freq[u]<=4
            else:paths.add(u)
            states=[buf[j:j+16] for j in range(0,len(buf),16)]
            assert not roots.intersection(states) and states[-1] not in past and states[-1] not in states[:-1]
            hits+=bool(past.intersection(states[:-1]));past.update(states[:-1]);roots.add(states[-1])
            families[z['family']].add(a)
        summ[a]=dict(n=len(book),elo=stats.mean(z['elo'] for z in book),phase=stats.mean(len(z['moves']) for z in book),material=stats.mean(abs(z['material']) for z in book),months=Counter(z['month'] for z in book),families=Counter(z['family'] for z in book),overlap=hits)
        print(a,len(book),hits,flush=True)
 write18('lineage.json',dict(n=len(exact),families=len(families),shared=sum(len(v)>1 for v in families.values()),books=summ))
if __name__=='__main__':main()
