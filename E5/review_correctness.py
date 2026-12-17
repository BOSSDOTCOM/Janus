"""Independent read-only E5 correctness audit. Run python -B review_correctness.py from E5."""
assert __debug__

# Check factor partitions, label coefficients and checksums.
from pathlib import Path as P
import itertools as it,csv,collections,json,re
j=json.load(open('plans.json'))
vertices=collections.Counter()
sweep={k:collections.Counter() for k in ('auto','random','axis')}
def part(a):
    for ids in it.product(range(len(a)),repeat=len(a)):
        if sorted(set(ids))!=list(range(max(ids)+1)): continue
        yield tuple(sorted(sum(x for i,x in zip(ids,a) if i==q) for q in set(ids)))
for idx,r in enumerate(j['factors']):
    fam,s=divmod(idx,64)
    rays=[[],[],[],[]]
    for d in range(64):
        row=d//8-s//8;file=d%8-s%8
        if d==s or (fam and abs(row)!=abs(file)) or (not fam and row*file):continue
        g=((row<0)+2*((row*file<0) if fam else (file!=0))) if fam else 2*(file!=0)+(row+file<0)
        rays[g].append((max(abs(row),abs(file)),1<<d))
    rays=[sum(m for _,m in sorted(line)[:-1]) for line in rays]
    sets=[m for m in rays if m]
    assert sorted(sets)==sorted(r['groups'])
    def cost(ms):return len(ms),sum(2**m.bit_count() for m in ms)
    admissible={p for p in part(sets) if cost(p)[1]<=128}
    assert len(admissible)==r['count'] and tuple(sorted(r['random'])) in admissible
    assert cost(r['auto'])==min(map(cost,admissible))
    axis=[k for k in [sum(rays[:2]),sum(rays[2:])] if k]
    assert tuple(sorted(axis)) in admissible
    for tag,p in [('auto',r['auto']),('axis',axis),('random',r['random'])]:
        sweep[tag][cost(p)]+=1
    vertices[len(sets),len(admissible)]+=1
print(vertices)
for tag,counts in sweep.items():
    print(tag,sum(k*n for (k,b),n in counts.items()),sum(b*n for (k,b),n in counts.items()),counts)
for n,e in enumerate(j['fusion']):
    for p in range(3):
        out=[sum((k>>p&1)*w for k,w in zip(e['basis'],row)) for row in e['coef']]
        assert out==[1]+([int(p!=1)] if n&1 else [])+([int(p==2)] if n&2 else [])
rows=list(csv.DictReader(open('checks.csv')))
assert len(rows)==1368 and len({(r['id'],r['task']) for r in rows})==1368
raw={l.split('|')[2]:l.split('|') for l in P('roots.txt').read_text().splitlines()}
exp=P('qexpected.txt').read_text().splitlines()
tape=P('oracle.tape').read_text().splitlines()
assert len(exp)==len(tape)==len(raw)*3
for r in rows:
    key=r['id'];assert [r['split'],r['stratum']]==raw[key][:2]
    if r['task'].startswith('q') or r['task']=='null':
        i=list(raw).index(key)*3+['q2','q4','null'].index(r['task'])
        score,nodes,cut,n=map(int,exp[i].split())
        assert n==len(tape[i].split())-1==int(tape[i].split()[0])
        assert int(r['digest'])==(score+32000+(nodes+1000003*cut+100000000003*n)*65536)%2**64
        assert n==int(r['asked']) and nodes==int(r['nodes'])
print('oracle tape and digests OK')
sums=[tuple(sum(x[i:i+2]) for i in (0,2,4)) for line in open('positions.txt') if (x:=list(map(int,line.split('|')[2].split(','))))]
print(len(sums),list(map(max,zip(*sums))))
assert all(0<=t<=m<=a<512 for a,m,t in sums)

# Replay the order-sensitive checksums over all mixed, partial and fused roots.
from pathlib import Path as P
import csv,sys,collections
sys.path.insert(0,'../E4/chess/chess-1.11.2')
import chess
rows={(r['id'],r['task']):r for r in csv.DictReader(open('checks.csv'))}
fenmap={k:(l,tuple(map(int,a.split(',')))) for k,l,a,ch in (line.split('|') for line in open('positions.txt'))}
def rights(b):
    return sum((bool(b.castling_rights&(1<<s))<<j) for j,s in enumerate([7,0,63,56]))
def mk(m):
    return m.from_square*512+m.to_square*8+(m.promotion-1 if m.promotion else 0)
def key(b,m):
    if b.is_castling(m): return (7,-m.to_square,0,0)
    return (1.5 if b.is_en_passant(m) else b.piece_type_at(m.from_square),m.from_square,m.to_square,-(m.promotion or 0))
def stamp(b):
    return b.occupied_co[1]^(b.occupied_co[0]*31)^(65*rights(b)+(1+b.ep_square if b.ep_square is not None else 0))
def add(b,demand=1,req=3):
    global h
    l,a=fenmap[b.fen(en_passant='fen')]
    active=sum(a[:2])
    v=active+512*sum(a[2:4])*bool(req&1)+262144*sum(a[4:])*bool(req&2)
    h=[(prev*1000003+stamp(b)+w)%(1<<64) for prev,w in zip(h,[active,active*demand,v])]
    return l
def visit(depth):
    moves=sorted(b.legal_moves,key=lambda m:key(b,m))
    keep=set(sorted(moves,key=mk)[:2]) if depth==0 else set()
    if depth==0:ct['noCaptureRoots']=int(not any(map(b.is_capture,moves)))
    for m in moves:
        cap=b.is_capture(m);ep=b.is_en_passant(m);prom=bool(m.promotion);castle=b.is_castling(m)
        ct['castles']+=castle;ct['promos']+=prom;ct['ep']+=ep;ct['captures']+=cap
        ask=cap or prom or (mk(m)*2654435761)%2**32 <2**30
        ct['nodes']+=1;ct['asked']+=ask
        b.push(m);add(b,ask,int(not cap)+2*int(cap or prom))
        if m in keep:visit(depth+1)
        b.pop()
total=collections.Counter()
for row in open('roots.txt'):
    s,g,i,fen=row.strip().split('|')
    b=chess.Board(fen)
    h=[0]*3;ct=collections.Counter(nodes=1,asked=1)
    add(b)
    visit(0)
    for k,t in enumerate(['all','partial','fusion']):
        r=rows[i,t]
        assert h[k]==int(r['digest']),(t,i,h[k],r['digest'])
        for keyname,num in ct.items():
            val=ct['nodes'] if keyname=='asked' and t!='partial' else num
            assert val==int(r[keyname]),(i,keyname,val,r[keyname])
    total.update(ct)
print('mixed replay identifiers',len(rows)//6,total)

# Reconstruct the signed contribution tape and search counters.
import sys,csv,collections
sys.path.insert(0,'../E4/chess/chess-1.11.2')
import chess
views={k:(l,list(map(int,a.split(','))),int(ch)) for k,l,a,ch in (line.split('|') for line in open('positions.txt'))}
weights=[0,100,320,330,500,900,0];stats=collections.Counter()
def dfs(b,L,a,h,ply):
    global n,c
    n+=1
    moves,x,check=views[b.fen(en_passant='fen')]
    if not moves:return ply-30000 if check else 0
    if check and L:q=-32000
    else:
        diff=x[0]-x[1];e.append(diff)
        q=diff
        for w,p in zip(weights[1:],(b.pawns,b.knights,b.bishops,b.rooks,b.queens)):
            q+=w*((p&b.occupied_co[1]).bit_count()-(p&b.occupied_co[0]).bit_count())
        if not b.turn:q=-q
        if not L:return q
        if q>=h:c+=1;return q
    active=[]
    for u in moves.split(','):
        m=chess.Move.from_uci(u)
        if check or m.promotion or b.is_capture(m):
            v=weights[m.promotion or 0]+(100 if b.is_en_passant(m) else weights[b.piece_type_at(m.to_square) or 0])
            active.append((-v,m.from_square,m.to_square,m.promotion,m))
    for *_,m in sorted(active):
        b.push(m);q=max(q,-dfs(b,L-1,-h,-max(q,a),ply+1));b.pop()
        if q>=h:c+=1;break
    return q
tape=iter(open('oracle.tape'));exp=iter(open('qexpected.txt'))
for line in open('roots.txt'):
    b=chess.Board(line.strip().split('|')[-1])
    for L,a,h in [(2,-32000,32000),(4,-32000,32000),(4,-1,0)]:
        e=[];n=c=0
        q=dfs(b,L,a,h,0)
        assert [len(e)]+e==list(map(int,next(tape).split()))
        assert [q,n,c,len(e)]==list(map(int,next(exp).split()))
        stats.update(dict(roots=1,nodes=n,eval=len(e),cut=c))
print(stats)
