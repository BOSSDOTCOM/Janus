"""Read-only independent E7 reconstruction. From E7: python -B review.py (no -O)."""
from pathlib import Path
from collections import defaultdict,Counter
from statistics import median
from random import Random
from hashlib import sha256
from math import ceil
import csv,json,os,sys
os.chdir(Path(__file__).resolve().parent)
assert __debug__
sys.path.insert(0,'../E4/chess/chess-1.11.2')
import chess
assert chess.__version__=='1.11.2'
def read(p):
    with open(p,newline='') as f:
        return list(csv.DictReader(f))
def bucket(data,key):
    z=defaultdict(list)
    for r in data:z[key(r)].append(r)
    return dict(z)
def interval(values):
    a=sorted(values)
    return tuple(round(a[int(len(a)*p)],4) for p in (.025,.975))
def mean(a):return sum(a)/len(a)
def num(row,n):return int(row[n])
def money(a,b):return 100*(1-b/a)
def frac(x):return round(x,4)
def gate(r):return int(num(r,'nodes')<=1378 and num(r,'legal')<=20 and num(r,'shift')>104)
def leaf(tree,r):
    v=tree[0]
    while 'key' in v:v=tree[v['left' if int(r[v['key']])<=v['threshold'] else 'right']]
    return v
def boardkey(b):return b._transposition_key() # Exact tuple ignoring clocks with legal EP.
manifest=Path('freeze.sha256').read_text().splitlines()
for line in manifest:
    h,p=line.split(' ',1)
    assert sha256(Path(p).read_bytes()).hexdigest()==h,p
print('frozen files',len(manifest))
model=json.loads(Path('fit/model.json').read_text())
source=json.loads(Path('data/source.json').read_text())
games={};positions={};ids=set();lines=set()
roots=defaultdict(set);hist=defaultdict(set);kids=defaultdict(set);fathers=defaultdict(set)
arms=['train','dev','test','natural','replica']
for arm,n in zip(arms,[128,48,64,32,64]):
    games[arm]=[]
    for item in Path('data/'+arm+'.txt').read_text().splitlines():
        group,g,fen,path=item.split('|')
        full,h=source[arm]['games'][g]
        assert full[:16]==g and g not in positions and full not in ids and h not in lines
        ids.add(full);lines.add(h)
        b=chess.Board()
        for m in path.split():
            hist[arm].add(boardkey(b));b.push_uci(m)
        assert b.is_valid() and fen==b.fen(en_passant='fen')
        k=boardkey(b);roots[arm].add(k)
        games[arm].append(g);positions[g]=(b,group)
        for m in b.legal_moves:
            b.push(m);c=boardkey(b);b.pop()
            kids[arm].add(c);fathers[c].add(g)
    assert len(games[arm])==n
assert len(set.union(*roots.values()))==336
tr=lambda obj:obj['train']|obj['dev']
for a in arms[2:]:
    print('shared with train/dev',a,'history',len(hist[a]&tr(hist)),'root/history',len(roots[a]&tr(hist)),
          'history/root',len(hist[a]&tr(roots)),'immediate neighborhoods',len((roots[a]|kids[a])&(tr(roots)|tr(kids))))
print('all shared immediate children',sum(len(x)>1 for x in fathers.values()),'child/root',len(set.union(*kids.values()) & set.union(*roots.values())))
for a in arms:
    for g in games[a]:
        b=positions[g][0]
        if fathers.get(boardkey(b)):print('child/root',g,a,fathers[boardkey(b)])
        if a in arms[2:] and boardkey(b) in tr(hist):print('history',g,a,b.ply())
for split,arm in [('training','train'),('development','dev')]:
    rr=read('fit/'+split+'.csv')
    assert len(rr)==3*len(games[arm])
    for d in [3,4,5]:
        pairs=bucket(read('evidence/'+arm+str(d)+'.csv'),lambda r:r['game'])
        chosen=[r for r in rr if int(r['depth'])==d]
        assert [r['game'] for r in chosen]==games[arm]
        for r in chosen:
            pm={x['method']:x for x in pairs[r['game']]};s=pm['skip'];b=pm['buy']
            assert int(r['gain'])==int(s['total'])-int(b['total'])
            assert all(s[k]==b[k]==r[k] for k in list(s)[28:46])
            assert leaf(model['nodes'],r)['act']==gate(r)
        print(split,d,'selected',sum(map(gate,chosen)),'gain',sum(int(r['gain'])*gate(r) for r in chosen))
cands=read('fit/candidates.csv')
assert len(cands)==48
valid=[r for r in cands if .025<=float(r['frequency'])<=.75]
best=max(valid,key=lambda r:(float(r['objective']),-int(r['size'])))
assert float(best['objective'])==model['chosen']['objective']
print('active count',len(valid),'best',best)
allcost={};digest={};raw=0;mask=2**64-1
for a in arms[2:]:
    for suffix in ['3','4','5','6','alt']:
        roots_in_order=games[a][:8] if suffix=='6' else games[a]
        z=read(f'evidence/{a}{suffix}.csv');raw+=len(z)
        groups=bucket(z,lambda r:r['game'])
        assert list(groups)==roots_in_order
        costs=Counter();gains=[];strata=defaultdict(list);buylist=[]
        for g,rows in groups.items():
            board,group=positions[g]
            m={r['method']:r for r in rows}
            assert len(rows)==len(m)==(17 if suffix=='4' else 8)
            s=m['skip'];w=m['buy'];selected=m['axiom']
            assert int(s['legal'])==board.legal_moves.count()
            assert int(s['nodes'])==int(s['prefix']) and s['token']==w['token']
            assert gate(s)==leaf(model['nodes'],s)['act']==int(selected['buy'])
            for k,r in m.items():
                assert r['group']==group and r['score']==s['score']
                assert num(r,'total')==sum(num(r,f) for f in ['exact','low','high'])
                assert num(r,'total')==num(r,'edges')+(1 if k=='direct' else int(r['d'])-1+num(r,'buy'))
                if k in ['simple','historical','parity','random','axiom']:
                    dest=w if num(r,'buy') else s
                    assert all(dest[t]==r[t] for t in r if t not in {'method','ns'})
                if k=='combo':assert r['total']==w['total'] and r['pv']==w['pv']
                costs[k]+=num(r,'total')
                if suffix=='4':
                    old=digest.get((a,k),0)
                    digest[a,k]=(old*6364136223846793005+(num(r,'score')%2**32)*65537+num(r,'total')*257+num(r,'key')+num(r,'buy'))&mask
            gap=num(s,'total')-num(w,'total')
            gains.append(gap)
            strata[group].append((num(s,'total'),gap*gate(s)))
            if gate(s):buylist.append((g,gap))
        allcost[a,suffix]=groups
        pos=sorted((v for v in gains if v>0),reverse=True)
        print(a,suffix,'skip/buy/active',*(costs[k] for k in ['skip','buy','axiom']),'saving%',frac(money(costs['skip'],costs['axiom'])),'buys',len(buylist),'positives',len(pos),'gross opportunity',sum(pos))
        if suffix!='4':continue
        assert costs['parity']==costs['skip']
        print('costs',costs.most_common()[::-1])
        print('selected',buylist)
        n=len(gains);print('opportunity %',frac(100*sum(pos)/costs['skip']),'top10',frac(sum(pos[:ceil(.1*n)])/sum(pos)),
              'among positives',frac(sum(pos[:ceil(.1*len(pos))])/sum(pos)),'max share',frac(pos[0]/sum(pos)),
              'matched random gain',mean(gains)*len(buylist))
        rng=Random(7407)
        def sample():
            pairs=[pair for items in strata.values() for pair in rng.choices(items,k=len(items))]
            return 100*sum(y for x,y in pairs)/sum(x for x,y in pairs)
        loo=[100*(costs['skip']-costs['axiom']-y)/(costs['skip']-x) for items in strata.values() for x,y in items]
        print('game CI',interval(sample() for _ in range(5000)),'leave one range',min(loo),max(loo))
    edges=bucket(read(f'evidence/{a}4.edges'),lambda r:r['game'])
    for g,children in edges.items():
        s=next(r for r in allcost[a,'4'][g] if r['method']=='skip')
        assert sum(num(r,'visits') for r in children)+1+num(s,'prefix')==num(s,'total')
    for d in ['3','4']:
        nested=read(f'evidence/inside_{a}{d}.csv')
        def clip(r,k):return max(num(r,'lo'),min(num(r,'hi'),num(r,k)))
        for r in nested:
            s=next(t for t in allcost[a,d][r['game']] if t['method']=='skip')
            assert r['baseRoot']==s['total'] and clip(r,'baseBound')==clip(r,'buyBound')
            assert num(r,'baseLocal')-num(r,'buyLocal')==num(r,'localGain')
            assert num(r,'baseRoot')-num(r,'buyRoot')==num(r,'totalGain')==num(r,'localGain')+num(r,'afterGain')
            if d=='4':
                e=edges[r['game']][num(r,'rank')]
                assert e['key']==r['key'] and e['visits']==r['baseLocal']
        print(a,d,'nested',len(nested),'favorable',sum(num(r,'totalGain')>0 for r in nested),'flips',sum(num(r,'totalGain')*num(r,'localGain')<0 for r in nested))
print('structural rows',raw)

# Reconstruct calibration from leg increments, independent of analysis scripts.
for i in (0,1):
    z=[r for period in range(3) for r in read(f'cal/period{period}_layout{i}.csv') if int(r['block'])>=0]
    assert len(z)==3*8*12*4
    for (profile,dose),rows in sorted(bucket(z,lambda r:(r['profile'],int(r['dose']))).items()):
        changes=[]
        for obs in bucket(rows,lambda r:(r['period'],r['block'])).values():
            assert ''.join(x['b'] for x in obs) in ('0110','1001')
            A,B=([x for x in obs if x['b']==p] for p in '01')
            assert num(B[0],'sweeps')*100==num(A[0],'sweeps')*(100+max(0,dose))
            changes.append(-money(sum(num(r,'ticks') for r in A),sum(num(r,'ticks') for r in B)))
        assert len(changes)==24
        print('cal',i,profile,dose,'abs med / rank7',frac(median(map(abs,changes))),frac(sorted(changes)[6]))
def measurements(file):
    z=read(file)
    for r in z:
        assert r['begin']==r['end']=='4' and int(r['cycles'])>0 and int(r['ns'])>0
        assert digest[r['split'],r['policy']]*int(r['reps'])&mask==int(r['digest'])
    return z
for i in [0,1]:
    records=measurements(f'evidence/main{i}.csv')
    assert len(records)==26*8
    for kind,cell in bucket(records,lambda r:r['kind']).items():
        assert len(cell)==104
        dif=[];adj=[];order=[];t=[[],[]]
        for b,obs in bucket(cell,lambda r:num(r,'block')).items():
            placement=''.join(r['label'] for r in obs)
            assert placement in ('ABBA','BAAB')
            assert [num(r,'leg') for r in obs]==[0,1,2,3]
            for r in obs:
                assert int(r['reps'])==1 and r['split']=='test'
                assert r['policy']==('axiom' if kind=='AB' and r['label']=='B' else 'skip')
            if b<0:continue
            order.append(placement)
            def times(part):
                return [mean([num(r,'ns')/1e6 for r in part if r['label']==p]) for p in 'AB']
            A,B=times(obs)
            t[0].append(A);t[1].append(B)
            dif.append(money(A,B))
            adj.append(abs(money(*times(obs[:2]))))
        assert order.count('ABBA')==order.count('BAAB')==12
        rng=Random(7481)
        print('main',i,kind,'A B ms',*[frac(median(x)) for x in t],'medians leg',*[frac(median(num(r,'ns')/1e6 for r in cell if num(r,'block')>=0 and r['label']==j)) for j in 'AB'],
              'signed savings, abs, first abs',*[frac(x) for x in (median(dif),median(map(abs,dif)),median(adj))],
              'CI',interval(median(rng.choices(dif,k=24)) for _ in range(10000)),
              'ABBA BAAB',*[frac(median(v for v,lbl in zip(dif,order) if lbl==p)) for p in ('ABBA','BAAB')],
              'first second',*[frac(median(s)) for s in (dif[:12],dif[12:])],'range',frac(min(dif)),frac(max(dif)))
    grid=measurements(f'evidence/grid{i}.csv')
    assert len(grid)==225
    for split,cell in bucket(grid,lambda r:r['split']).items():
        blocks=bucket(cell,lambda r:num(r,'block'))
        assert set(blocks)==set(range(-1,4))
        for j in (0,2):
            assert [r['policy'] for r in blocks[j]]==[r['policy'] for r in reversed(blocks[j+1])]
        times={}
        for p,obs in bucket(cell,lambda r:r['policy']).items():
            assert len(obs)==5
            times[p]=frac(median(int(o['ns'])/int(o['reps'])/1e6 for o in obs if int(o['block'])>=0))
        assert len(times)==15
        print('grid',i,split,sorted(times.items(),key=lambda z:z[1]))

def index(m):
    return m.from_square*512+m.to_square*8+(m.promotion-1 if m.promotion else 0)
for a in ['test','replica']:
    ledger=Path('proof')/(a+'4')
    trials=bucket(read(ledger/'replies.csv'),lambda r:r['id'])
    decisions=read(ledger/'decisions.csv')
    assert [r['id'] for r in decisions]==games[a][:24]
    nullStrict=wideStrict=0
    for d in decisions:
        g=d['id']
        b=positions[g][0].copy(stack=False)
        child=next(m for m in b.legal_moves if index(m)==num(d,'child'));b.push(child)
        rows=trials[g];threshold=num(d,'beta')
        assert len(rows)==num(d,'legal') and {index(m) for m in b.legal_moves}=={num(x,'key') for x in rows}
        s=next(r for r in allcost[a,'4'][g] if r['method']=='buy')
        assert s['score']==d['score'] and s['total']==d['base']
        for x in rows:
            v,t,w=(num(x,k) for k in ('exact','thresholdScore','wideScore'))
            if v>=threshold:assert threshold<=t<=v and threshold<=w<=v
            else:assert v<=t<threshold and w==v
        wins=[x for x in rows if num(x,'exact')>=threshold]
        assert len(wins)==num(d,'success')
        best=[x for x in wins if num(x,'exact')==max(num(y,'exact') for y in wins)]
        def pick(z,metric):return min(z,key=lambda r:(num(r,metric),num(r,'key')))
        for eligible,name in [(wins,'cheap'),(best,'top')]:
            assert pick(eligible,'nullVisits')['key']==d[name]
        def strict(metric):return num(pick(wins,metric),metric)<num(pick(best,metric),metric)
        nullStrict+=strict('nullVisits')
        wideStrict+=strict('wideVisits')
    print('proof',a,'replies',sum(map(len,trials.values())),'null/wide events',nullStrict,wideStrict)
for a in arms[2:]:
    primary=allcost[a,'4']
    scores=[]
    for g,methods in primary.items():
        choices={r['method']:r for r in methods}
        s=choices['skip']
        scores.append((sha256(g.encode('ascii')).digest(),num(s,'total')-num(choices['buy'],'total'),s))
    for name,tree in model['rankers'].items():
        order=sorted(scores,key=lambda x:(-leaf(tree,x[2])['mean'],x[0]))
        print('offline gains',a,name,*[sum(y for _,y,_ in order[:ceil(p*len(order)/100)]) for p in (1,5,10,25,50,100)])

