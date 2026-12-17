"""Independent E10 timing audit. New checks run only outside primary acquisition."""
from ledger import *
import subprocess as sp

def verify(file,table):
    records=list(read(file));r=records[0]
    arm=r['arm'];name=file.stem;d,e,a=config(r)
    size=sum(1 for t in records if t['round']==t['block']==t['leg']=='0' and t['kind'] in ('AA','grid'))
    assert size>0 and len(records)%size==0
    series=defaultdict(list);members={};per=defaultdict(Counter)
    zeroCpu=0;sums=defaultdict(Counter);unknown=0
    for j in range(0,len(records),size):
        part=records[j:j+size];r=part[0];leg=int(r['leg']);kind=r['kind']
        rnd=int(r['round']);b=int(r['block']);m=pair(r)
        batch=int(r['batch']);reps=int(r['reps']);label=r['label']
        path=tuple(t['game'] for t in part)
        assert len(set(path))==size and members.setdefault(b,path)==path
        assert r['arm']==arm and config(r)==(d,e,a)
        assert min(int(t['ns']) for t in part)>0 and sum(int(t['ns']) for t in part)<=batch
        assert int(r['cycles'])>0
        zeroCpu+=r['cpu']=='0'
        for t in part:
            assert all(t[k]==r[k] for k in 'arm d ev arch round block kind leg label m slots reps batch cpu cycles'.split())
            assert reps==(20+(kind=='dose' and label=='B') if kind!='warm' and name.startswith('cal') else 1)
            cause=t['game'],d,e,a,*m
            if cause in table:
                assert tuple(z*reps for z in digest(table[cause]))==digest(t),(file,cause)
            else:
                assert '--partial' in sys.argv,(file,cause)
                unknown+=1
            if kind=='AB':per[t['game']][label]+=int(t['ns'])
            if kind=='grid':sums['game'][m]+=int(t['ns'])
        v=series[rnd,kind,b]
        if kind!='warm':assert leg==len(v)
        else:assert leg==0 and label=='A' and rnd==-1
        v.append((m,label,batch,int(r['cycles'])))
    blocks=len(members);n=size*blocks
    G=groups[arm][:n]
    assert set(members)==set(range(blocks)) and len(G)==n and set(G)==set(sum(members.values(),()))
    methods=[p[0] for p in series.pop((-1,'warm',0))]
    print(name,arm,'games / rows / unmatched / zero CPU legs',n,len(records),unknown,zeroCpu)
    if (0,'grid',0) in series:
        assert len(series)==2*blocks
        for b in range(blocks):
            order=[t[0] for t in series[0,'grid',b]]
            assert sorted(order)==sorted(methods) and order==[t[0] for t in series[1,'grid',b]][::-1]
            for ir in (0,1):
                for m,L,dt,_ in series[ir,'grid',b]:
                    assert L=='A'
                    sums['batch'][m]+=dt
        print('grid',[(k,round(v/2e6,4)) for k,v in sorted(sums['game'].items(),key=lambda kv:kv[1])][:8])
        return sums
    dose='dose' if name.startswith('cal') else 'AB'
    wanted=[(0,'AA'),(0,dose)]
    if dose=='AB':wanted.append((1,'AB'))
    assert len(series)==len(wanted)*blocks and len(methods)==2
    for ir,k in wanted:
        patterns=Counter()
        for b in range(blocks):
            row=series[ir,k,b]
            patterns[''.join(t[1] for t in row)]+=1
            for m,L,_,_ in row:assert m==methods[int(k!='AA' and L=='B')]
        assert patterns=={'ABBA':blocks//2,'BAAB':blocks//2}
    def vec(side,kind=dose,passes=(0,1),metric=2):
        return [sum(t[metric] for r in passes for t in series[r,kind,b] if t[1]==side) for b in range(blocks)]
    c0,c1=(vec(c,'AA',(0,)) for c in 'AB')
    noise=[-pct(a,b) for a,b in zip(c0,c1)]
    duration=median(c0+c1)/2e6
    qualified=median(map(abs,noise))<=5 and abs(median(noise))<=2 and duration>=20
    print('A/A median absolute, signed, worst, ms, eligible',*[round(x,4) for x in (median(map(abs,noise)),median(noise),max(map(abs,noise)),duration)],qualified)
    if dose=='dose':
        p=[-pct(a,b) for a,b in zip(vec('A',passes=(0,)),vec('B',passes=(0,)))]
        assert methods==[(6,1024)]*2 and blocks==12 and size==2
        print('dose positive, median, eligible',sum(z>0 for z in p),median(p),sum(z>0 for z in p)>=10 and 2<=median(p)<=8)
        return
    assert len(G)==128 and size==8 and blocks==16
    x,y=vec('A'),vec('B')
    X=[[per[i][c] for i in G] for c in 'AB']
    print('methods, ms, %, block CI',methods,*[round(sum(k)/4e6,5) for k in (x,y)],round(pct(sum(x),sum(y)),5),interval(x,y))
    print('round savings, cycles savings',*[round(pct(*[sum(vec(c,passes=(ir,))) for c in 'AB']),5) for ir in (0,1)],round(pct(*[sum(vec(c,metric=3)) for c in 'AB']),5))
    contrast(G,*X)
    if '--point' not in sys.argv:
        endpoints=[]
        for unit,(a,b) in [('game',X),('block',(x,y))]:
            endpoints.extend(interval(a,b,10193))
            print('frozen seed 10193',unit,endpoints[-2:])
        f=base/'analysis/timing.csv'
        if f.exists():
            reported=next(h for h in read(f) if h['name']==name)
            claim=[float(reported[k]) for k in ('msA','msB','lo','hi','blockLo','blockHi')]
            got=[sum(x)/4e6,sum(y)/4e6,*endpoints]
            assert all(abs(u-v)<1e-6 for u,v in zip(claim,got)),(name,claim,got)
            print('reported totals and both intervals reconciled')
        print('mirror pooled ms round 0 then 1',[[round(sum(vec(c,passes=(p,)))/2e6,5) for c in 'AB'] for p in (0,1)])
        # T is the allowed fractional increase, 0.02. Positive margin favors passing.
        margin=[1.02*a-b for a,b in zip(x,y)]
        from statistics import mean,stdev
        # One two-sided 95% paired t lower endpoint for n=16 (15 df).
        lo=mean(margin)-2.13145*stdev(margin)/(len(margin)**0.5)
        print('secondary one-block t margin as % of mean price',round(100*lo/mean(x),4))
    return methods

def nominations(info):
    A=[(1,89),(2,89),(4,409),(5,682)]+[(m,680) for m in range(14,22)]+[(22,1024),(24,1024)]
    B=[(m,1024) for m in [6,7,9]]
    for unit in ['game','batch']:
        t=info['screen0'][unit]+info['screen1'][unit]
        assert set(t)==set(A+B+[(99,1024)])
        choose=lambda methods:min(methods,key=lambda v:(t[v],v[0]))
        a,b=choose(A),choose(B)
        win=choose([a,b])
        nominees=dict(A=a,B=b,W=win,C=win if win[1]==1024 else (6,1024))
        print('nominations',unit,nominees,[(k,round(v/4e6,5)) for k,v in sorted(t.items(),key=lambda kv:kv[1])])
        if unit=='game':
            selected=nominees
            if (base/'choice.json').is_file():
                locked=json.loads((base/'choice.json').read_text())
                for k,(m,w) in selected.items():
                    name=str(m) if w==1024 else str(m)+':'+str(w)
                    assert name==locked[k] and abs(locked['ms'][name]-t[m,w]/4e6)<1e-7
    return selected

def audits():
    if (base/'freeze.sha256').is_file():
        lines=(base/'freeze.sha256').read_text().splitlines()
        for line in lines:
            h,p=line.split(' ',1)
            assert sha256((base/p.strip()).read_bytes()).hexdigest()==h,p
        print('frozen identities',len(lines))
    table=ledger()
    if (Path(__file__).parent/'recheck.csv').exists():
        for r in read(Path(__file__).parent/'recheck.csv'):
            assert digest(table.setdefault((r['game'],*config(r),*pair(r)),r))==digest(r)
    info={}
    for f in sorted((base/'dev').glob('*.csv'))+sorted(raw.glob('*.csv')):
        if 'cycles' in next(read(f),{}):info[f.stem]=verify(f,table)
    print('total clock files',len(info))
    if 'screen1' in info:
        picked=nominations(info)
        if '--complete' in sys.argv:
            assert len(info)==28
            for arm in ['test','replica']:
                for i in ['0','1']:
                    assert info[arm+'engine'+i]==[(99,1024),picked['W']]
                    assert info[arm+'science'+i]==[picked['A'],picked['B']]
                for suffix in ['cap','depth','raytime','alttime']:
                    q=info[arm+suffix+'0']['batch']+info[arm+suffix+'1']['batch']
                    costs=sorted(q.items(),key=lambda p:p[1])
                    print(arm,suffix,'ms by configuration',[(k,round(v/4e6,4)) for k,v in costs])
                    if suffix=='cap':
                        print('eligible within 16KiB payload faster than A',[(k,round(v/4e6,4)) for k,v in costs if slotsize(k[0])*k[1]<=16384 and v<q[picked['A']]])
                        for i in '01':
                            sampled=info[arm+suffix+i]['batch']
                            print('survey capacity',i,'M99 to M24, M6 to M24, M24 to M7 %',*[round(pct(sampled[x,1024],sampled[y,1024]),4) for x,y in [(99,24),(6,24),(24,7)]])
            print('all 28 files checked across',sum(sum(1 for row in read(f)) for d in (base/'dev',raw) for f in d.glob('*.csv') if 'cycles' in next(read(f),{})),'clock rows')
        return info,picked
if __name__=='__main__':audits()
