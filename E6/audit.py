"""Read-only E6 review. Python -B audit.py. No native programs or project analysis modules."""
import csv,sys,os,hashlib,re
from collections import defaultdict,Counter
from statistics import median
from random import Random
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
assert __debug__
sys.path.insert(0,'../E4/chess/chess-1.11.2')
import chess
assert chess.__version__=='1.11.2'
P=Path('evidence/run')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
for line in (P/'lock.txt').read_text().splitlines()[1:]:
    h,f=line.split(' ',1)
    assert sha(P/f.split(chr(92))[-1] if ':' in f else Path(f))==h,f
for m in ['asan','ubsan','portable']:assert sha(P/(m+'.csv'))==sha(P/'census.csv')
assert [list(map(int,line.split()[:2])) for line in (P/'mutations').read_text().splitlines()]==[[0,0]]+[[i,1] for i in range(1,8)]
for k,h in enumerate(['f26ff1455787ac558e856983fe8fdcb9ec7bd1bb80d06c4f5ce981589c1e997a',
                      '3e603911b73f1180f6bc82023b421c98fcdde24b58cfe37631bb3d723db27065']):
    assert sha(P/f'layout{k}.csv')==h
# A legal forward push off the king file cannot reveal a slider unless the
# source is nonterminal on a horizontal or diagonal ray. Verify usable bits.
masks=[int(t,16) for t in re.findall(r'0x([a-f0-9]+)ULL',Path('bench/derived.h').read_text())]
assert len(masks)==128
different=0
for j,M in enumerate(masks):
    side,k=divmod(j,64)
    for s in range(8,56):
        dy=s//8-k//8;dx=s%8-k%8
        line=dx!=0 and (dy==0 or abs(dx)==abs(dy))
        stop=s%8 in (0,7)
        hand=(s!=k and (not line or stop))
        if hand!=bool(M>>s&1):
            different+=1
            assert s+(8 if side==0 else -8)==k
assert different==96
hand='eager reuse late hand first'.split()
eligible=hand+' auto cache select hybrid stage defer'.split()
methods=eligible+['oracle','prefix']
labels=methods+['duplicate']
tasks=['q2','q4','null']
mask=2**64-1
trace=iter(Path('corpus/trace.txt').read_text().splitlines())
weights=[0,100,320,330,500,900,0]
header={};fullDigest=defaultdict(int);nodes=Counter();individual={};census={}
def key(m):return m.from_square*512+m.to_square*8+(m.promotion-1 if m.promotion else 0)
def check(b,d,ply,lo,hi,incoming,C):
    move,depth,alpha,beta,ev,v,cut,state=map(int,next(trace).split())
    assert (move,depth,alpha,beta)==(incoming,ply,lo,hi)
    C['nodes']+=1
    checkers=b.is_check()
    L=list(b.legal_moves)
    T=[m for m in L if checkers or m.promotion or b.is_capture(m)]
    if d:
        C['emit']+=len(T);C['lists']+=1
    assert state==(0 if L else 1 if checkers else 2)
    if not L:
        assert ev==99999 and cut==0 and v==(ply-30000 if checkers else 0)
        return v
    value=-32000
    if not checkers or not d:
        material=sum(w*(len(b.pieces(i,b.turn))-len(b.pieces(i,not b.turn))) for i,w in enumerate(weights) if w)
        influence=sum((1 if b.color_at(s)==b.turn else -1)*b.attacks_mask(s).bit_count() for s in chess.scan_forward(b.bishops|b.rooks|b.queens))
        value=material+influence;C['evals']+=1
        assert value==ev
    else:assert ev==99999
    if not d:assert cut==0 and v==value;return v
    if value>=hi:
        assert cut==1 and value==v
        C['cuts']+=1;C['stand_moves']+=len(T);C['stand']+=1
        return v
    def priority(m):
        target=1 if b.is_en_passant(m) else b.piece_type_at(m.to_square)
        return (-weights[target or 0]-weights[m.promotion or 0],key(m))
    C['ordered']+=len(T)
    kind=0
    for i,m in enumerate(sorted(T,key=priority)):
        b.push(m)
        value=max(value,-check(b,d-1,ply+1,-hi,-max(value,lo),key(m),C))
        b.pop()
        if value>=hi:
            kind=2;C['cuts']+=1;C['cutfirst']+=i==0
            C['discarded']+=len(T)-1-i
            break
    assert kind==cut and v==value
    return v
for root in Path('corpus/roots.txt').read_text().splitlines():
    sp,group,ident,fen=root.split('|')
    b=chess.Board(fen)
    exact=None
    for t in tasks:
        score,n,c,e=map(int,next(trace).split());C=Counter()
        assert check(b,2 if t=='q2' else 4,0,-1 if t=='null' else -32000,0 if t=='null' else 32000,-1,C)==score
        assert (n,c,e)==(C['nodes'],C['cuts'],C['evals'])
        assert b.fen(en_passant='fen')==fen
        if t=='q4':exact=score
        if t=='null':assert exact<=score<=-1 or 0<=score<=exact
        header[sp,ident,t]=score,n,c,e
        census[sp,ident,t]=C
        digest=(score%2**32)*1000003+n*10007+e*97+c
        fullDigest[sp,t]=(fullDigest[sp,t]*0x9e3779b185ebca87+digest)&mask
        nodes[sp,t]+=n
        if sp=='test' and t=='q4':individual[ident]=(digest,n)
assert next(trace,None) is None and len(header)==720 and len(individual)==96
seen=set();agg=defaultdict(Counter)
for r in csv.DictReader(open(P/'census.csv')):
    sp,id_,t,m=[r[k] for k in ('split','id','task','method')]
    k=sp,id_,t
    assert (k,m) not in seen and m in methods
    seen.add((k,m))
    assert header[k]==tuple(int(r[x]) for x in ['score','nodes','cuts','evals'])
    q=Counter({field:int(r[field]) for field in list(r)[5:]})
    assert q['played']==q['picks']==q['nodes']-1 and q['eval_calls']>=q['evals']
    assert q['validate']==q['rejected']+q['legal_validated']
    assert q['cutfirst']==census[k]['cutfirst']
    if m in ['eager','reuse']:
        assert all(q[f]==census[k][f] for f in 'emit lists stand_moves ordered discarded'.split())
    agg[sp,t,m]+=q
assert len(seen)==720*13
print('extra auto evaluations',[(k,v['eval_calls']-v['evals']) for k,v in agg.items() if k[-1]=='auto' and v['eval_calls']!=v['evals']])
print('trace cases, visits, semantic and census rows',len(header),sum(nodes.values()),len(seen))
for m in methods:
    q=agg['test','q4',m]
    print(m,*(f'{f}={q[f]}' for f in 'nodes cuts evals eval_calls lists full emit pseudo played stand_moves discarded cutfirst witness hits probe success validate rejected'.split()))
def read(file):
    table=defaultdict(lambda:defaultdict(dict));orders=defaultdict(dict)
    count=0;zero=0
    for row in csv.DictReader(open(P/file)):
        count+=1
        sp,t,m=[row[k] for k in ('split','task','method')]
        slot,b,reps,n,ns,cpu,cycles,digest=[int(row[k]) for k in 'slot block reps nodes ns cpu_ns cycles digest'.split()]
        if file=='latency.csv':
            h,expected=individual[sp];assert t=='q4' and reps==128
        else:
            h=fullDigest[sp,t];expected=nodes[sp,t]
            assert reps==(expected+31999)//expected
        assert n==expected and digest==(h*reps)&mask and cycles>0 and ns>0
        zero+=cpu==0
        assert m not in orders[sp,t,b]
        orders[sp,t,b][m]=slot
        assert b not in table[sp,t][m]
        table[sp,t][m][b]=ns/reps
    for (sp,t),cell in table.items():
        expected=['eager','reuse','oracle','prefix'] if file=='screen.csv' else labels
        N=len(expected);B=9 if file=='latency.csv' else 2*N
        assert set(cell)==set(expected)
        pos=Counter();pairs=Counter()
        for i in range(-2,B):
            order=orders[sp,t,i]
            assert sorted(order.values())==list(range(N))
            if i<0:continue
            a=sorted(order,key=order.get)
            pos.update(order.items());pairs.update(zip(a,a[1:]))
        assert all(set(v)==set(range(-2,B)) for v in cell.values())
        if file!='latency.csv':
            assert len(pos)==N*N and set(pos.values())=={2}
            assert len(pairs)==N*(N-1) and set(pairs.values())=={2}
    print(file,count,'zero thread samples',zero)
    return table
s=read('screen.csv')['dev','q4']
print('screen', {k:median(v[i] for i in range(8)) for k,v in s.items()})
assert len(read('latency.csv'))==96
for version in [0,1]:
    data=read(f'layout{version}.csv')
    assert len(data)==12
    for cell,obs in data.items():
        D={k:median(v[b] for b in range(28)) for k,v in obs.items()}
        winner=min(hand,key=D.get)
        aa=100*median(abs(obs['duplicate'][i]/obs['eager'][i]-1) for i in range(28))
        def savings(x):
            c=min(x[m] for m in hand)
            return [100*(1-x['auto']/c),100*(1-c/x['eager']),100*(1-x['auto']/x['hand'])]
        print(version,*cell,winner,'AA, auto, conventional, vs hand',*(round(x,3) for x in [aa]+savings(D)))
        if cell==('test','q4'):
            print('q4 us',{m:round(D[m]/1000,4) for m in labels})
            print('ranges us',[(m, min(v[i] for i in range(28))/1000,max(v[i] for i in range(28))/1000) for m,v in obs.items() if m in ('auto','duplicate','eager')])
            print('relative to simple %',{m:round(100*(1-D[m]/D[winner]),3) for m in labels})
            rng=Random(61909)
            Z=[]
            for i in range(5000):
                I=rng.choices(range(28),k=28)
                Z.append(savings({m:median(obs[m][b] for b in I) for m in hand+['auto']}))
            print('CI',[(round(sorted(a)[125],3),round(sorted(a)[4875],3)) for a in zip(*Z)])
            for cycle in [range(14),range(14,28)]:
                print('cycle',savings({m:median(obs[m][b] for b in cycle) for m in hand+['auto']}))
