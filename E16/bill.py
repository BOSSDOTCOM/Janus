from student import *
def summary():
 out={}
 for a in ['dev','policy',*'abc']:
    t=allrows(a);r=rows16(a)
    b=[z['broad'] for z in r if 'broad' in z]
    selected=[z for z in r[:1000] if z['ok']]
    s=out[a]=dict(screen=sum(z['ms'] for z in t),forced=sum(q['ms'] for z in selected for q in z['old']),
       labeled=sum(z['labelms'] for z in r),discarded=sum(z['labelms'] for z in r if not z['ok']),
       broad=sum(z['ms']+(z.get('labelms',0) if not z.get('shared') else 0) for z in b),
       rows=len(t),labels=len(r),fit=len(selected),clipped=sum(abs(z['target'])==125 for z in selected),
       shared=sum(z.get('shared',False) for z in b),capture=sum(z.get('capture',False) and z['ok'] and q['ok'] for q in r if 'broad' in q for z in [q['broad']]),reject=Counter(q['reason'] for q in t),
       screeningWall=sum(z['ms']+z.get('labelms',0) for z in t if 'slot' not in z))
    if a not in list('abc'):continue
    t=load('training/'+a+'.json')
    s['arms']={}
    for k in ['Frozen','More','Sham','Full']+rules:
        v=t['results'][k]
        cost=sum(v.get(key,0) for key in ['ms','extra','compile','queries','startup'])
        raw=sum(t['bill'][1:])+cost
        dev=out['policy']['screen']+out['policy']['labeled']+3817.361 if k in rules else 0
        name=load('map.json')[a][k]
        final=next(z[3] for z in load('built/final.json')['items'] if z[0]==name)
        arm=s['arms'][k]=dict(delta=cost,sharedRate=raw,cold=raw+dev+final,amortized=raw+dev/100+final,build=final)
        if 'queries' not in v:continue
        o=action(a,k);tr=o['trace']
        paid=[z for z in tr if all(z['answers'])]
        cnt=Counter()
        for p in paid:
            u=consequences(r[p['slot']],p['answers'],partial(a))
            cnt['better' if u>0 else 'worse' if u<0 else 'same']+=1
        arm.update(touched=len(tr),completed=len(paid),visits=sum(q['it']['n'] for e in tr for q in e['answers'] if q),measured=o['spent'],elapsed=o['elapsed'],inference=o['overhead'],proxy=cnt)
 for k in ['val','test','repeat']:
    scans=[load(f'probe/{k}/{i:03}.json') for i in range(len(book16(k)))]
    out[k]=dict(teacher=sum(z['teacher'] for z in scans),search=sum(z['ordinary'] for z in scans))
 save('results/bill.json',out)
def hand():
 from develop import study
 data=[r for r in data16('policy') if r['slot']<700];w=fit(data,steps=3)
 y=load('study.json')
 val=[r for r in data16('policy') if r['slot']>=700]
 report={}
 for rule in ['Margin','Instability','Ridge']:
    for gate in [[1,.5,1],[3,2.5,1],[3,.5,1]]:
        p=policy|dict(gate=gate)
        # Offline replay of first-answer rule at common measured branch prices.
        cap=len(data)*policy['unit']/2
        ids=[];u=0;cost=0
        for _,_,j,r,x in schedule(data,w,rule,p):
            if cap-cost<p['unit']:break
            v=y[str(r['slot'])];cost+=v[j]['ms']
            if not decide(gate,reveal(r,v[j],w,j)):continue
            if cap-cost<p['unit']:break
            ids.append(r['slot']);cost+=v[1-j]['ms'];u+=consequences(r,v,w)
        z=fit([fresh(r,y[str(r['slot'])]) if r['slot'] in ids else r for r in data],initial=w,steps=7)
        report[rule+str(gate)]=dict(n=len(ids),cost=cost,utility=u,mae=st.mean(min(250,abs(t['target']-dot(t['B'],z))) for t in val))
 save('results/hand.json',report)
if __name__=='__main__':summary();hand()
