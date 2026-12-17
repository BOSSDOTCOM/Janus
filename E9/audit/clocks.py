"""Verify clock files independently against E9 structural rows."""
from review import *
def summary(a,b):
    return f'{sum(a)/4e6:.5f} -> {sum(b)/4e6:.5f} ms, {pct(sum(a),sum(b)):.5f}%'
def clock(file,data,ledger):
    r=data[0];name=file.stem;arm=r['arm']
    anchor=(r['arm'],int(r['d']),int(r['ev']),int(r['pvs']))
    assert anchor[0] in named
    size=sum(1 for t in data if t['round']=='0' and t['block']=='0' and t['leg']=='0' and t['kind']=='grid')
    if not size:size=sum(1 for t in data if t['round']=='0' and t['block']=='0' and t['leg']=='0' and t['kind']=='AA')
    assert size and len(data)%size==0
    members={}; series=defaultdict(list); cpu0=0; dt=0
    pergame=defaultdict(Counter)
    for j in range(0,len(data),size):
        rows=data[j:j+size];r=rows[0];block=int(r['block']);kind=r['kind']
        path=tuple(z['game'] for z in rows)
        assert len(set(path))==size and members.setdefault(block,path)==path
        method=int(r['method']);label=r['label'];rnd=int(r['round']);batch=int(r['batch'])
        assert anchor==(r['arm'],int(r['d']),int(r['ev']),int(r['pvs']))
        assert batch>=sum(int(z['ns']) for z in rows)>0 and int(r['cycles'])>0
        cpu0+=r['cpu']=='0';dt+=batch
        reps=int(r['reps'])
        assert reps==(20+(kind=='dose' and label=='B') if name.startswith('cal') and rnd>=0 else 1)
        for z in rows:
            assert int(z['ns'])>0 and all(z[k]==r[k] for k in 'arm d ev pvs round block kind leg label method reps batch cpu cycles'.split())
            ref=ledger[(z['game'],*anchor[1:],0 if method==200 else method)]
            assert digest(z)==tuple(t*reps for t in ref)
            if kind=='AB':pergame[z['game']][label]+=int(z['ns'])
        arr=series[rnd,kind,block]
        if kind!='warm':assert int(r['leg'])==len(arr)
        arr.append((method,label,batch,int(r['cycles'])))
    count=size*len(members);chunks=len(members)
    ids=named[arm][:count]
    assert len(ids)==count and set(sum(members.values(),()))==set(ids) and set(members)==set(range(chunks))
    methods=[t[0] for t in series.pop((-1,'warm',0))]
    print(name,'games',count,'size',size,'records',len(data),'zero CPU legs',cpu0,'elapsed s',round(dt/1e9,3))
    if (0,'grid',0) in series:
        assert len(series)==2*chunks
        costs=Counter()
        for b in range(chunks):
            a=[t[0] for t in series[0,'grid',b]]
            z=[t[0] for t in series[1,'grid',b]]
            assert a==z[::-1] and sorted(a)==sorted(methods)
            for rnd in (0,1):
                for m,_,dt,_ in series[rnd,'grid',b]:
                    costs[m]+=dt
        print('grid',[(k,round(costs[k]/2e6,4)) for k in sorted(costs,key=costs.get)[:8]])
        return costs
    dose='dose' if name.startswith('cal') else 'AB'
    tests=[(0,'AA'),(0,dose)]
    if dose=='AB':tests.append((1,'AB'))
    assert len(series)==len(tests)*chunks and len(methods)==2
    for rnd,kind in tests:
        patterns=Counter()
        for b in range(chunks):
            row=series[rnd,kind,b]
            patterns[''.join(t[1] for t in row)]+=1
            for m,label,ns,cycles in row:
                assert m==methods[int(kind!='AA' and label=='B')]
        assert patterns=={'ABBA':chunks//2,'BAAB':chunks//2}
    def vec(arm,kind=dose,passes=(0,1),metric=2):
        return [sum(t[metric] for r in passes for t in series[r,kind,b] if t[1]==arm) for b in range(chunks)]
    aa=[pct(a,b) for a,b in zip(vec('A','AA',(0,)),vec('B','AA',(0,)))]
    legs=[t[2]/1e6 for b in range(chunks) for t in series[0,'AA',b]]
    ok=median(map(abs,aa))<=5 and abs(median(aa))<=2 and median(legs)>=20
    print('A/A abs, signed, max abs, median ms',*[round(x,4) for x in (median(map(abs,aa)),median(aa),max(map(abs,aa)),median(legs))],'qualified',ok)
    if dose=='dose':
        penalties=[-pct(a,b) for a,b in zip(vec('A',passes=(0,)),vec('B',passes=(0,)))]
        assert methods==[0,0] and count==24 and size==2 and arm=='dev' and anchor[1:]==(5,0,1)
        passed=sum(x>0 for x in penalties)>=10 and 2<=median(penalties)<=8
        print('dose positive',sum(x>0 for x in penalties),'of',len(penalties),'median',round(median(penalties),4),'qualified',passed)
        return None
    assert count==256 and size==8 and name.startswith(arm) and anchor[1:]==(5,0,1)
    x,y=vec('A'),vec('B')
    ref=next(t for t in read(base/'analysis/timing.csv') if t['name']==name)
    assert abs(float(ref['msA'])-sum(x)/4e6)<1e-6 and abs(float(ref['msB'])-sum(y)/4e6)<1e-6
    print('methods',methods,summary(x,y),'paired blocks',interval(x,y))
    # Child position windows and order can change visit mix. Per-visit work is diagnostic.
    visits=[sum(ledger[g,*anchor[1:],m][0] for g in ids) for m in methods]
    print('effective ns per visit',[round(sum(cost)/4/n,4) for cost,n in zip((x,y),visits)])
    print('passes, cycles',*[round(pct(*[sum(vec(c,passes=(r,))) for c in 'AB']),4) for r in (0,1)],round(pct(*[sum(vec(c,metric=3)) for c in 'AB']),4))
    contrast(ids,*[[pergame[g][c] for g in ids] for c in 'AB'])
    return methods
if __name__=='__main__':
    from nominate import nominee
    manifest=(base/'freeze.sha256').read_text().splitlines()
    for line in manifest:
        code,f=line.split(' ',1)
        assert sha256((base/f).read_bytes()).hexdigest()==code,f
    print('frozen records',len(manifest))
    picked=nominee()
    ledger=structurals()
    costs={}
    for file in sorted(raw.glob('*.csv')):
        if not file.stem.startswith('compact') and 'batch' in next(read(file),{}):
            costs[file.stem]=clock(file,list(read(file)),ledger)
    print('clock files',len(costs))
    assert len(costs)==36
    print('structural rows',sum(sum(1 for r in read(f)) for d in [base/'survey',raw] for f in d.glob('*.csv') if 'outerProbe' in next(read(f),{})))
    for arm in ('test','replica'):
        for layout in ('0','1'):
            assert costs[arm+'main'+layout]==[picked['A'],picked['B']]
            assert costs[arm+'bridge'+layout]==[0,picked['W']]
            assert costs[arm+'memory'+layout]==[1,8]
        pool=costs[arm+'5grid0']+costs[arm+'5grid1']
        h=[*range(18),*range(68,74)]
        assert all(m in pool for m in h)
        print(arm,'D5 32 fastest hand, A, B, W, inherited compact:',[(m,round(pool[m]/4e6,4)) for m in (min(h,key=pool.get),*picked.values(),200)])
        print('hand faster than A',[(m,round(pool[m]/4e6,5)) for m in h if pool[m]<pool[picked['A']]])
        for group in ('5','4','6','alt','ray'):
            for layout in '01':
                c=costs[arm+group+'grid'+layout]
                print(arm,group,layout,'M8 vs M0/200/1/54 %',*[round(pct(c[m],c[8]),4) if m in c else '-' for m in [0,200,1,54]])
