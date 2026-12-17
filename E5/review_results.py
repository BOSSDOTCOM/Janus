"""Independent read-only E5 audit. Run python -B review_results.py from E5."""
from pathlib import Path
from collections import defaultdict,Counter
from statistics import median
from random import Random
from hashlib import sha256
from math import ceil
import csv
assert __debug__
for file,digest in [('test.csv','2b0c00e6f0023dcea937855df6ee8e851e5b9636b2d2e496564a1013bec4caa7'),('test.csv.log','45211d36b224fe286079128e3b104a5743ee923d23fd42daf802f1c04b6cc277')]:
    assert sha256(Path(file).read_bytes()).hexdigest()==digest
for file in ['suite.freeze','policy.freeze']:
    for row in Path(file).read_text().splitlines()[1:]:
        digest,path=row.split()
        assert sha256(Path(path).read_bytes()).hexdigest()==digest,path
tasks='all partial q2 q4 null fusion'.split()
groups='opening crowded closed open tactical quiet sparse check'.split()
candidates='full byte expert static context handcap autocap simple factor random axis node blank separate manual fused eager shared lazy'.split()
chosen=dict(zip(tasks,[candidates[int(i)] for i in Path('policy.txt').read_text().split()]))
ref=defaultdict(list)
for r in csv.DictReader(open('checks.csv')):
    ref[r['split'],r['task'],r['stratum']].append((int(r['digest']),int(r['nodes']),int(r['captures'])))
def checksum(rows):
    a=0
    for h,n,c in rows:a=(a*0x100000001b3+h)%(2**64)
    return a
def raw(name):
    for r in csv.DictReader(open(name+'.csv')):
        t,g,m=r['task'],r['stratum'],r['method']
        k,i,n,p,ns=map(int,[r['block'],r['order'],r['roots'],r['reps'],r['ns']])
        s=r['split'];ids=ref[s,t,g]
        if name=='screen':s='screen'
        pilot=r['kind']=='pilot'
        if m!='blank' or t not in ('all','partial'):
            assert int(r['digest'])==checksum(ids[:n])*p%2**64
        if pilot:
            assert n==2 and p==16 and m!='blank' and r['choice']==m
            key=t,g,m
            assert k not in pilots[key]
            pilots[key][k]=ns,i
            continue
        assert n==len(ids) and int(r['nodes'])==sum(z[1] for z in ids)
        assert p==ceil((12000 if name=='test' else 6000)/int(r['nodes']))
        key=s,t,g,m
        assert k not in values[key] and ns>0
        values[key][k]=ns/p
        orders[key][i]+=int(k>=0)
        if m in ['offline','init','periodic']:logged[t,g,m].add(r['choice'])
        else:assert r['choice']==m
values=defaultdict(dict);orders=defaultdict(Counter);logged=defaultdict(set);pilots=defaultdict(dict)
for file in ['screen','dev','test']:raw(file)
def scalar(s,t,g,m):
    v=values[s,t,g,m];return median(x for i,x in v.items() if i>=0)
def total(s,t,m):return sum(scalar(s,t,g,m) for g in (['random'] if s=='shift' else groups))
for key,d in values.items():
    s,t,g,m=key
    n=12 if s=='screen' else 14 if s=='dev' else 22 if t=='fusion' else 18
    width=3 if s=='screen' else 7 if s=='dev' and t=='fusion' else 11 if t=='fusion' else n
    assert set(d)==set(range(-2,n)) and orders[key]==Counter({i:n//width for i in range(width)})
c=sum(c for g in groups for _,_,c in ref['dev','all',g])
full=total('screen','all','full')
print('gate',full,c,3.533*c/full,.478*c,1-total('screen','all','blank')/full)
fee={};picks={}
for line in Path('test.csv.log').read_text().splitlines():
    if line.startswith('decide '):
        _,s,g,t,m,ns=line.split()
        fee[t,g]=int(ns);picks[t,g]=m
print('controls',len(values),len(pilots),len(picks))
assert (sum(len(d) for d in values.values()),sum(len(d) for d in pilots.values()))==(28768,2376)
for t in tasks:
    fusion=t=='fusion'
    pool=candidates[13:] if fusion else candidates[:12]
    hand=['manual','separate'] if fusion else 'full byte expert handcap simple axis'.split()
    eligible=pool+['duplicate','offline','init','periodic','classify']+([] if fusion else ['blank'])
    assert chosen[t]==min(pool,key=lambda m:total('dev',t,m))
    charges={}
    for g in groups+['random']:
        def rank(m):
            d=pilots[t,g,m]
            assert set(d)=={-1,0,1,2}
            return median(d[k][0] for k in (0,1,2)),d[2][1]
        picked=min(pool,key=rank)
        assert picked==picks[t,g]
        for m,w in [('offline',chosen[t]),('periodic',picked),('init',picks[t,'opening'])]:
            assert logged[t,g,m]=={w}
        charges[g]=fee[t,g]+sum(ns for m in pool for ns,_ in pilots[t,g,m].values())
    print('pilot choices',[picks[t,g] for g in groups])
    sizes=range(22 if fusion else 18)
    def shiftvals(m):return values['shift',t,'random',m]
    def divergence(m,b):
        return 100*median(abs(shiftvals(m)[i]/shiftvals(b)[i]-1) for i in sizes)
    print('shift AA, alias absolute, alias saving',
        divergence('duplicate','manual' if fusion else 'full'),
        divergence('offline',chosen[t]),
        100*(1-total('shift',t,'offline')/total('shift',t,chosen[t])))
    R={g:{m:[values['test',t,g,m][k] for k in sizes] for m in eligible} for g in groups}
    D={m:total('test',t,m) for m in eligible}
    print('\n',t,'dev',chosen[t],'hand',min(hand,key=D.get),'fixed',min(pool,key=D.get),
          'oracle',round(sum(min(map(median,(R[g][m] for m in pool))) for g in groups),2))
    print('ns', {m:round(D[m],2) for m in D})
    devcost=sum(int(r['ns']) for r in csv.DictReader(open('dev.csv')) if r['task']==t and r['method'] in pool)
    devbase='manual' if fusion else 'full'
    devnoise={g:median(abs(values['dev',t,g,'duplicate'][i]/values['dev',t,g,devbase][i]-1) for i in range(14)) for g in groups}
    print('development charge, AA flags',devcost,{g:x for g,x in devnoise.items() if x>.05})
    for m,charge in [('init',charges['opening']),('periodic',sum(charges[g] for g in groups))]:
        print('billing',m,charge,'one sweep',round(D[m]+charge,2),'reuse vs offline (if paying same charge once)',ceil(charge/(D['offline']-D[m])) if D['offline']>D[m] else 'never')
    aa={g:[abs(x/y-1) for x,y in zip(R[g]['duplicate'],R[g]['manual' if fusion else 'full'])] for g in groups}
    print('AA',round(100*median(sum(aa.values(),[])),3),'flags',[g for g in groups if median(aa[g])>.05])
    pairs=[('fused','separate'),('fused','manual'),('shared','manual'),('lazy','manual')] if fusion else [
       ('autocap','best'),('static','best'),('static','autocap'),('factor','axis'),('factor','random'),('factor','byte'),('factor','full')]
    pairs += [('offline','best'),('periodic','offline'),('init','offline')]
    print('per-group oracle gap',100*(1-sum(min(median(R[g][m]) for m in pool) for g in groups)/min(D[m] for m in pool)))
    def saving(d,m,b):
        return 100*(1-d[m]/(min(d[j] for j in hand) if b=='best' else d[b]))
    need=sorted(set(hand)|{x for p in pairs for x in p if x!='best'})
    samples={p:[] for p in pairs}; rng=Random(515009)
    for draw in range(3000):
        d=dict.fromkeys(need,0)
        for g in groups:
            indices=rng.choices(sizes,k=len(sizes))
            for m in need:
                vals=R[g][m];d[m]+=median(vals[i] for i in indices)
        for pair in pairs:samples[pair].append(saving(d,*pair))
    shift={m:total('shift',t,m) for m in need}
    for p,z in samples.items():
        z.sort()
        loo=[saving({m:D[m]-median(R[g][m]) for m in need},*p) for g in groups]
        print(*p,'pct, CI, leaveout, shift',*(round(q,3) for q in [saving(D,*p),z[74],z[2924],min(loo),max(loo),saving(shift,*p)]))
