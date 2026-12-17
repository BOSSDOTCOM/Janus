"""E8 review-only audit. python -B clockreview/check.py from E8. No project imports or native executions."""
from collections import Counter,defaultdict
from pathlib import Path
from statistics import median
from random import Random
from hashlib import sha256
import os, csv, json
assert __debug__
os.chdir(Path(__file__).resolve().parents[1])
def read(p):
    with open(p, newline='') as f: return list(csv.DictReader(f))
def digest(path):return sha256(path.read_bytes()).hexdigest()
freeze=Path('freeze.sha256').read_text().splitlines()
for row in freeze:
    h,file=row.split(' ',1);assert digest(Path(file))==h,file
print('matching freeze entries',len(freeze))
build=json.loads(Path('build.json').read_text())
for j in [0,1]:
    binary=Path('../out')/f'time{j}.exe'
    if binary.is_file():
        print(binary,'archived binary matches',digest(binary)==build['time'+str(j)][-1])
P=Path('raw')
fixed=[0,1,2,3,5,12,13,14,15,18,19,100,101,102,103]
challengers=[4,6,7,8,16,17,62,64,72]
pool=fixed+challengers
def logtext(p):return p.read_text(encoding='utf-16' if p.read_bytes().startswith(b'\xff\xfe') else 'utf-8-sig')
periods=[(k+ix,float(s)) for period in (1,2) for k,ix,s in [x.split() for x in logtext(P/f'period{period}.log').splitlines()]]
expected=['devtime0','cal0','devtime1','cal1']
for i,ar in enumerate([['test','replica'],['replica','test']]):
    expected.extend(g+x+str(i) for g in ar for x in ('main','bridge'))
expected.extend(g+t+'grid'+str(i) for i in (1,0) for g in ('test','replica') for t in ('4','5','alt','pvs','ray'))
assert [name for name,t in periods]==expected and all(0<t<220 for k,t in periods)
ids={a:[x.split('|')[1] for x in Path(f'data/{a}.txt').read_text().splitlines()] for a in ['test','replica','dev']}
def amt(a,b):return 100*(1-b/a)
def compact(xs):return ' '.join(f'{x:.4f}' for x in xs)
def stats(xs):return compact([min(xs),median(xs),max(xs)])
def ci(pairs):
    rng=Random(8851)
    samples=[]
    for _ in range(5000):
        x,y=zip(*rng.choices(pairs,k=len(pairs)))
        samples.append(amt(sum(x),sum(y)))
    samples.sort()
    return samples[125],samples[4875]
def aggregate(pairs):
    a,b=zip(*pairs);return amt(sum(a),sum(b))
refs={}
def reference(tag):
    if tag not in refs:
        refs[tag]={(r['game'],int(r['method'])):r for r in read(P/(tag+'.csv'))}
    return refs[tag]
n_obs=0;elapsed=0;both=defaultdict(Counter);grids=defaultdict(Counter);zeros=0
for name,seconds in periods:
    arm='test' if name.startswith('test') else 'replica' if name.startswith('replica') else 'dev'
    cal=name.startswith('cal')
    pair='main' in name or 'bridge' in name
    tag='dev' if arm=='dev' else arm+'4' if pair else name[:-5]
    m=[0,0] if cal else [15,64] if 'main' in name else [0,15] if 'bridge' in name else pool if tag=='dev' or tag.endswith('4') else [0,1,5,15,64] if tag.endswith('ray') else [0,1,5,7,15,64]
    n=48 if cal else 768 if pair else 256 if tag=='dev' else 32 if tag.endswith('5') else 96
    size=2 if cal else 32
    ref=reference(tag)
    log=(P/(name+'.log')).read_text().split()
    assert log[2:]==['qpc','10000000','Search','78752','Board','136','Ranked','20']
    rows=read(P/(name+'.csv'))
    n_obs+=len(rows)
    assert len(rows)==len(m)*size+n*(8 if cal else 12 if pair else 2*len(m))
    groups={};legs=defaultdict(list);grid=defaultdict(list);game=defaultdict(Counter)
    AB='dose' if cal else 'AB'
    spent=0;warming=[]
    obs=Counter()
    for off in range(0,len(rows),size):
        leg=rows[off:off+size];r=leg[0]
        block=int(r['block']);k=int(r['round']);kind=r['kind'];b=r['label']=='B';p=int(r['method'])
        reps=1 if not cal or k<0 else 20+int(kind=='dose' and b)
        batch=int(r['batch']);spent+=batch
        assert batch>=sum(int(t['ns']) for t in leg)>0
        zeros+=r['cpu']=='0'
        order=tuple(x['game'] for x in leg)
        assert groups.setdefault(block,order)==order
        for v in leg:
            assert all(v[key]==r[key] for key in 'arm d ev pvs round block kind leg label method reps batch cpu cycles'.split())
            assert v['arm']==arm and int(v['cycles'])>0 and int(v['ns'])>0 and int(v['reps'])==reps
            old=ref[v['game'],p]
            assert (old['d'],old['eval'],old['pvs'])==(v['d'],v['ev'],v['pvs'])
            assert all(int(v[key])==reps*int(old[key]) for key in ('n','key','value'))
            if kind=='AB':
                game[v['game']][int(b)]+=int(v['ns'])
                obs[v['game'],int(b)]+=1
            if kind=='grid':both[name[:-1]][p]+=int(v['ns'])
        if k<0:
            assert kind=='warm' and block==0
            warming.append(p)
        elif kind=='grid':
            assert int(r['leg'])==len(grid[k,block])
            grid[k,block].append(p)
            grids[name][p]+=batch
        else:
            assert kind in ('AA',AB) and int(r['leg'])==len(legs[k,block,kind])
            assert p==m[int(b and kind!='AA')]
            legs[k,block,kind].append((r['label'],batch,int(r['cycles']),int(r['cpu'])))
    elapsed+=spent
    assert spent/1e9<seconds+.02
    assert warming==m and len(groups)==n//size and set(sum(groups.values(),()))==set(ids[arm][:n])
    if grid:
        assert len(grid)==2*n//size
        assert len({tuple(grid[k,b]) for k,b in grid})==2
        assert all(sorted(grid[0,b])==sorted(m) and grid[0,b]==grid[1,b][::-1] for b in groups)
        continue
    def compute(k,b,kind,metric=1):
        block=legs[k,b,kind]
        return tuple(sum(z[metric] for z in block if z[0]==lbl) for lbl in 'AB')
    passes=[0] if cal else [0,1]
    for k,kind in [(0,'AA')]+[(j,AB) for j in passes]:
        pattern=Counter(''.join(z[0] for z in legs[k,b,kind]) for b in groups)
        assert pattern=={'ABBA':12,'BAAB':12}
    aa=[-amt(*compute(0,j,'AA')) for j in groups]
    dur=[z[1]/1e6 for j in groups for z in legs[0,j,'AA']]
    med=median(map(abs,aa))
    print(name,'AA abs, signed penalty, leg ms, max abs',compact([med,median(aa),median(dur),max(map(abs,aa))]))
    assert med<=5 and abs(median(aa))<=2
    if cal:
        dose=[-amt(*compute(0,j,AB)) for j in groups]
        positive=sum(t>0 for t in dose)
        print('dose',positive,stats(dose))
        assert positive>=18 and median(dose)>=2
        continue
    assert median(dur)>=20 and set(obs.values())=={4} and len(obs)==1536
    def totals(x):return [tuple(map(sum,zip(*(compute(k,b,'AB',x) for k in passes)))) for b in range(24)]
    batches=totals(1)
    games=[tuple(game[g][b] for b in (0,1)) for g in ids[arm]]
    x,y=map(sum,zip(*games))
    loo=[amt(x-a,y-b) for a,b in games]
    perpass=[aggregate([compute(k,b,'AB') for b in range(24)]) for k in passes]
    batch_rel=[amt(*compute(k,b,'AB')) for k in passes for b in range(24)]
    signs=Counter(1 if a>b else 0 if a==b else -1 for a,b in games)
    print(' main or bridge ms',compact([sum(col)/4e6 for col in zip(*batches)]),'saving batch/game',compact([aggregate(batches),aggregate(games)]),
          'pass',compact(perpass),'batch median',round(median(batch_rel),4))
    print(' CI game',compact(ci(games)),'block',compact(ci(batches)),'leave min/max',compact([min(loo),max(loo)]),'cycles',round(aggregate(totals(2)),4),'game signs',signs)
    # Independent resampling above used source and numeric block order.
    # After that pass, match first-seen order to reconcile Monte Carlo differences.
    first_games=[tuple(game[g][b] for b in (0,1)) for g in game]
    first_blocks=[batches[i] for j,i,typ in legs if typ=='AB' and j==0]
    print(' CI in capture order',compact(ci(first_games)),compact(ci(first_blocks)))
    retained=['n','value','key','pv','gen','ev','scored','edges','cuts','first','hits','exact','high','low','prefix']
    matched=[v for g,v in zip(ids[arm],games) if all(ref[g,m[0]][h]==ref[g,m[1]][h] for h in retained)]
    counts=[sum(int(ref[g,p]['n']) for g in ids[arm]) for p in m]
    print(' matched counters',len(matched), 'subgroup saving',round(aggregate(matched),4) if matched else None,
          'visits saved and per visit overhead',compact([amt(*counts),100*((1-aggregate(batches)/100)*counts[0]/counts[1]-1)]))
    print(' total visits, generated, scored, cuts, hits by method',[[sum(int(ref[g,p][field]) for g in ids[arm]) for field in 'n gen scored cuts hits'.split()] for p in m])
print('checked rows',n_obs,'measured s, zero thread legs',round(elapsed/1e9,4),zeros)
dev=reference('dev')
base=sum(int(dev[g,0]['n']) for g in ids['dev'])
ct=both['devtime']
competition={int(r['method']):r for r in read(P/'contest.csv')}
recipe={}
for p in pool:
    losses=sorted((max(0,int(dev[g,p]['n'])-int(dev[g,0]['n'])) for g in ids['dev']),reverse=True)
    tail=(5*sum(losses[:12])+4*losses[12])/64
    recipe[p]=ct[p]/ct[0]+.1*tail*256/base
    assert abs(recipe[p]-float(competition[p]['objective']))<1e-10
    assert abs(ct[p]/4e6-float(competition[p]['ms']))<1e-10
print('winner fixed',min(fixed,key=ct.get),'challenger',min(challengers,key=recipe.get))
for label,tot in both.items():
    print(label,'fastest',min(tot,key=tot.get),'hand',min(set(tot)&set(fixed),key=tot.get),
          'ms',sorted((round(t/4e6,3),p) for p,t in tot.items())[:5])

for name,t in grids.items():
    print(name,'ms by batch, 0 15 64',compact([t[p]/2e6 for p in (0,15,64)]),'best fixed',min(set(t)&set(fixed),key=t.get))

