"""Independent read-only E5 supplementary audit. Run python -B review_transfer.py from E5."""
from pathlib import Path
from statistics import median
from collections import Counter,defaultdict
from random import Random
from hashlib import sha256
import csv
import sys
assert __debug__
p=Path('transfer')
for line in (p/'follow.freeze').read_text().splitlines()[1:]:
    h,f=line.split()
    assert sha256((p/f).read_bytes()).hexdigest()==h
assert sha256((p/'timed.csv').read_bytes()).hexdigest()=='6890052d693aae7c6123dfbe40c2851d43d7f575336eabf38c43b43dd0ba1bc0'
old=[s.strip().split('|') for s in open('games.txt')]
ids={x[2] for x in old};paths={x[4] for x in old}
logs=[list(map(int,line.split()[1:3]+line.split()[-1:])) for line in open(p/'timed.csv.log') if line.startswith('game ')]
assert len(logs)==8
sys.path.insert(0,'../E4/chess/chess-1.11.2')
import chess
assert chess.__version__=='1.11.2'
sequence=iter((p/'sequence.txt').read_text().splitlines())
earlier={line.strip().split('|')[-1] for line in open('roots.txt')}
cross=Counter()
def mk(m):
    return m.from_square*512+m.to_square*8+(m.promotion-1 if m.promotion else 0)
def key(b,m):
    if b.is_castling(m):return (7,-m.to_square,0,0)
    return (1.5 if b.is_en_passant(m) else b.piece_type_at(m.from_square),m.from_square,m.to_square,-(m.promotion or 0))
def contribution(b):
    a=sum(b.attacks_mask(s).bit_count() for s in chess.scan_forward(b.bishops|b.rooks|b.queens))
    rights=sum((bool(b.castling_rights&(1<<s))<<j) for j,s in enumerate([7,0,63,56]))
    stamp=b.occupied_co[1]^(b.occupied_co[0]*31)^(65*rights+(1+b.ep_square if b.ep_square is not None else 0))
    return stamp+a
def compute(b):
    val=contribution(b);n=1
    moves=sorted(b.legal_moves,key=lambda m:key(b,m))
    keep=set(sorted(moves,key=mk)[:2])
    for m in moves:
        b.push(m);n+=1
        val=(1000003*val+contribution(b))%2**64
        if m in keep:
            for reply in sorted(b.legal_moves,key=lambda z:key(b,z)):
                b.push(reply);n+=1
                val=(1000003*val+contribution(b))%2**64
                b.pop()
        b.pop()
    return val,n
for g,row in enumerate(open(p/'heldout.txt')):
    k,path=row.strip().split('|')
    assert k not in ids and path not in paths and 32<=len(path.split())==logs[g][0]<=112
    ids.add(k);paths.add(path)
    b=chess.Board();value=work=0
    for u in path.split():
        game,counts,fen=next(sequence).split(' ',2)
        assert int(game)==g and fen==b.fen(en_passant='fen')
        cross[fen]+=1
        digest,nodes=compute(b)
        assert int(counts)==nodes
        value=(value*0x31874361+digest)%2**64
        work+=nodes
        b.push_uci(u)
    assert logs[g][1:]==[work,value]
assert g==7 and next(sequence,None) is None
print('distinct raw FENs, prior roots in common',len(cross),len(cross.keys() & earlier))
A=defaultdict(dict);slots=Counter();adj=Counter();seq={}
for r in csv.DictReader(open(p/'timed.csv')):
    g,i,j,n=map(int,[r['game'],r['trial'],r['order'],r['reps']]);m=r['method']
    roots,nodes,s=logs[g]
    assert (int(r['roots']),int(r['nodes']))==(roots,nodes)
    assert n==(23999+nodes)//nodes and int(r['digest'])==n*s%2**64
    assert i not in A[g,m]
    A[g,m][i]=int(r['ns'])/n
    if i<0:continue
    seq[g,i,j]=m;slots[g,j,m]+=1
    if j:adj[g,seq[g,i,j-1],m]+=1
assert len(A)==48 and all(set(a)==set(range(-2,18)) for a in A.values())
assert len(slots)==288 and len(adj)==240 and set(adj.values())==set(slots.values())=={3}
assert all(x!=y for _,x,y in adj)
H='full byte expert'.split()
M=H+['static','context','duplicate']
G=range(8);B=range(18)
def group(g,idx):return {m:median(A[g,m][k] for k in idx) for m in M}
def total(gs):return {m:sum(x[m] for x in gs) for m in M}
def saving(x):return 100*(1-x['static']/min(x[m] for m in H))
d=[group(g,B) for g in G];T=total(d);w=min(H,key=T.get)
print(sum(s[0] for s in logs),sum(s[1] for s in logs),T,w,saving(T))
for g,x in enumerate(d):
    print('game',g,min(H,key=x.get),'% savings', {m:round(100*(1-x['static']/x[m]),2) for m in M},
          'AA',round(100*median(abs(A[g,'duplicate'][i]/A[g,'full'][i]-1) for i in B),2))
print('aggregate % savings',{m:round(100*(1-T['static']/T[m]),3) for m in M})
print('leave-one-out',[round(saving(total(d[:i]+d[i+1:])),3) for i in G])
print('AA',100*median(abs(A[g,'duplicate'][i]/A[g,'full'][i]-1) for g in G for i in B))
rng=Random(51005)
within=sorted(saving(total([group(g,rng.choices(B,k=18)) for g in G])) for _ in range(3000))
games=sorted(saving(total(rng.choices(d,k=8))) for _ in range(3000))
for q in [within,games]:print(q[74],q[2924])
