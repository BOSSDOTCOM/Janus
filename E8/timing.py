from analysis import *
def cell(label):
    data=read(label); calibration=label.startswith('cal')
    legs=defaultdict(list)
    for x in data:
        if x['kind']=='warm':continue
        legs[int(x['round']),int(x['block']),x['kind'],int(x['leg'])].append(x)
    groups=defaultdict(list)
    for (r,b,k,j),a in legs.items():
        assert len(a)==(2 if calibration else 32)
        assert all(row['batch']==a[0]['batch'] for row in a)
        groups[r,b,k].append(a)
    for kind in ['AA','dose' if calibration else 'AB']:
        obs=[];games=defaultdict(lambda:[0,0]);ab=defaultdict(lambda:[0,0])
        for (r,b,k),block in groups.items():
            if k!=kind:continue
            order=''.join(a[0]['label'] for a in block)
            assert order in ('ABBA','BAAB')
            assert len(set(tuple(x['game'] for x in a) for a in block))==1
            for a in block:
                for row in a:games[row['game']][int(row['label']=='B')]+=int(row['ns'])
            def times(col):
                return [sum(int(a[0][col]) for a in block if a[0]['label']==z)/2 for z in 'AB']
            A,B=times('batch');C,D=times('cpu');E,F=times('cycles')
            ab[b][0]+=A;ab[b][1]+=B
            item=dict(sample=label,kind=k,round=r,block=b,order=order,A=A/1e6,B=B/1e6,saving=pct(A,B),cpuA=C/1e6,cpuB=D/1e6,cyclesA=E,cyclesB=F)
            log('blocks',**item);obs.append(item)
        reps=2 if kind=='AB' else 1
        for r in range(reps):
            assert Counter(x['order'] for x in obs if x['round']==r)=={'ABBA':12,'BAAB':12}
        def agg(f):return sum(x[f] for x in obs)/reps
        diff=[x['saving'] for x in obs]
        signed=st.median(diff);absolute=st.median(map(abs,diff))
        leg=st.median(int(a[0]['batch'])/1e6 for key,a in legs.items() if key[2]==kind)
        a,b=zip(*games.values());c,d=zip(*ab.values())
        lo,hi=boot(a,b,['all']*len(a)) if kind=='AB' else ('','')
        lc,hc=boot(c,d,['all']*len(c))
        passes=[]
        for r in range(reps):
            passes.append(pct(*[sum(x[f] for x in obs if x['round']==r) for f in ('A','B')]))
        ok=absolute<=5 and abs(signed)<=2 and (leg>=20 or calibration)
        if kind=='dose':ok=sum(x<0 for x in diff)>=18 and signed<=-2
        log('times',sample=label,kind=kind,n=len(games),medianLeg=leg,medianSaving=signed,medianAbs=absolute,maxAbs=max(map(abs,diff)),
            A=agg('A'),B=agg('B'),saving=pct(agg('A'),agg('B')),gameRatio=pct(sum(a),sum(b)),gameLo=lo,gameHi=hi,batchLo=lc,batchHi=hc,
            looMin=loo(a,b)[0],looMax=loo(a,b)[1],pass1=passes[0],pass2=passes[-1],
            cpuA=agg('cpuA'),cpuB=agg('cpuB'),cyclesA=agg('cyclesA'),cyclesB=agg('cyclesB'),penalty=sum(x<0 for x in diff),control=ok if kind!='AB' else '')
for i in '01':
    cell('cal'+i)
    for arm in ['test','replica']:
        for label in ('main','bridge'):cell(arm+label+i)
        for task in ['4','5','alt','ray','pvs']:
            name=arm+task
            obs=read(name+'grid'+i)
            pool=defaultdict(list)
            for r in obs:
                if r['kind']=='grid':pool[int(r['method'])].append(r)
            def cost(m):
                legs={(x['round'],x['block']):int(x['batch']) for x in pool[m]}
                assert len(legs)*32==len(pool[m])
                return sum(legs.values())/2e6
            for m in pool:
                log('grid',sample=name,layout=i,method=m,n=len(pool[m])//2,ms=cost(m),vsPlain=pct(cost(0),cost(m)),vsFixed=pct(cost(15),cost(m)))
save()
for x in tables['times']:
    print(x['sample'],x['kind'],*[round(x[k],3) if x[k]!='' else '-' for k in ['A','B','saving','medianAbs','gameLo','batchLo']],x['control'])
