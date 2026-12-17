"""Audit the raw paired design, aggregate and analyse. No benchmark invocations."""
from pathlib import Path
import csv,sys,statistics as st,itertools as it,random,collections as co,hashlib,gzip,re
p=Path(sys.argv[1]).resolve()
target=Path(sys.argv[2]).resolve()
target.mkdir(exist_ok=True,parents=True)
def rows(name):
    with (p/name).open() as f:return list(csv.DictReader(f))
def write(name,data):
    with (target/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def grouped(rs,*keys):
    d=co.defaultdict(list)
    for r in rs:d[tuple(r[k] for k in keys)].append(r)
    return d
def quant(a,x):return sorted(a)[min(len(a)-1,int(len(a)*x))]
med=st.median
assert __debug__
extra=p.name in ('feb','mar')
archive=p.parent if extra else p
for row in (archive/'lock.txt').read_text().splitlines()[1:]:
    h,name=row.split(' ',1)
    path=Path(name)
    if extra:
        path=archive/path.name if path.name in ['trial.cpp','v0.exe','v1.exe'] else Path(__file__).resolve().parents[2]/Path(*path.parts[path.parts.index('Janus')+1:])
    elif path.is_absolute():path=p/path.name
    else:path=Path(__file__).resolve().parent.parent/path
    assert hashlib.sha256(path.read_bytes()).hexdigest()==h,path
counts=[]
for (s,t,m),grp in grouped(rows('census.csv'),'split','task','method').items():
    vals={k:(max if k=='witness_max' else sum)(int(r[k]) for r in grp) for k in list(grp[0])[5:] if k!='score'}
    assert vals['played']==vals['nodes']-len(grp)
    counts.append(dict(split=s,task=t,method=m,roots=len(grp),**vals))
write('counts.csv',counts)
plain=['eager','reuse','late','hand','first']
vals=[];code=[]
for layout in range(2):
    a=gzip.decompress((archive/f'v{layout}.asm.gz').read_bytes()).decode()
    syms=list(re.finditer(r'^([0-9a-f]+) <(.+)>:\r?$',a,re.M))
    for left,right in zip(syms,syms[1:]):
        if not any(x in left[2] for x in ['visit<','sweep<','prepare<','next<','generate_internal<']):continue
        section=a[left.end():right.start()]
        ops=re.findall(r'^\s*[0-9a-f]+:\s+(\w+)',section,re.M)
        def n(k):return sum(o.startswith(k) for o in ops)
        code.append(dict(layout=layout,address=left[1],span=int(right[1],16)-int(left[1],16),static=len(ops),branch=n('j')-n('jmp'),calls=n('call'),pext=n('pext'),symbol=left[2]))
    raw=rows('layout%d.csv'%layout)
    for (s,t),grp in grouped(raw,'split','task').items():
        pairs=co.Counter();positions=co.Counter()
        samples=co.defaultdict(list);cpu=co.Counter();ticks=co.Counter()
        for (b,),rs in grouped(grp,'block').items():
            assert len({r['digest'] for r in rs})==1
            if int(b)<0:continue
            ms=[r['method'] for r in rs]
            assert len(set(ms))==len(ms)==14
            pairs.update(zip(ms,ms[1:]))
            for i,r in enumerate(rs):
                assert int(r['slot'])==i
                m=r['method'];positions[m,i]+=1
                reps=int(r['reps']);nodes=int(r['nodes'])
                assert nodes*reps>=32000
                samples[m].append(int(r['ns'])/reps)
                cpu[m]+=int(r['cpu_ns']);ticks[m]+=int(r['cycles'])
        assert len(pairs)==182 and len(positions)==196 and set(pairs.values())==set(positions.values())=={2}
        assert all(len(v)==28 for v in samples.values())
        aa=med(abs(x/y-1) for x,y in zip(samples['duplicate'],samples['eager']))
        means={m:med(v) for m,v in samples.items()}
        baseline=min(plain,key=means.get)
        rng=random.Random(61909)
        ci=co.defaultdict(list);vs=co.defaultdict(list)
        for _ in range(5000):
            j=rng.choices(range(28),k=28)
            z={m:med([v[i] for i in j]) for m,v in samples.items()}
            ref=min(z[m] for m in plain)
            for m,x in z.items():
                ci[m].append(1-x/ref);vs[m].append(1-x/z['eager'])
            vs['best'].append(1-ref/z['eager'])
            vs['hand_late'].append(1-z['hand']/z['late'])
        for m,v in samples.items():
            base=means[baseline];z=means[m]
            vals.append(dict(layout=layout,split=s,task=t,method=m,conventional=baseline,nodes=nodes,ns=z,min_ns=min(v),p95=quant(v,.95),max_ns=max(v),ns_node=z/nodes,
                cpu_ns=cpu[m]/(28*reps),thread_cycles=ticks[m]/(28*reps),aa=aa,valid=aa<=.05,
                saving=1-z/base,low=quant(ci[m],.025),high=quant(ci[m],.975),vs_eager=1-z/means['eager'],lo_e=quant(vs[m],.025),hi_e=quant(vs[m],.975),
                best_e=1-base/means['eager'],best_low=quant(vs['best'],.025),best_high=quant(vs['best'],.975),
                hand_late=1-means['hand']/means['late'],hl_low=quant(vs['hand_late'],.025),hl_high=quant(vs['hand_late'],.975)))
        print(layout,s,t,baseline,round(base,1),'AA',round(100*aa,1),'auto',round(100*(1-means['auto']/base),2),'best over eager',round(100*(1-base/means['eager']),2))
write('times.csv',vals);write('symbols.csv',code)
if extra:sys.exit()
lat=[]
for (root,m),grp in grouped(rows('latency.csv'),'split','method').items():
    a=[int(r['ns'])/128 for r in grp if int(r['block'])>=0]
    assert len(a)==9
    lat.append(dict(root=root,method=m,nodes=grp[0]['nodes'],ns=med(a),min_ns=min(a),max_ns=max(a)))
write('roots.csv',lat)
