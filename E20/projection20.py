"""Report exact standing-option influence without treating score events as independent games."""
import pinpoint20 as p
from evidence20 import *
def source():
    src=obj('verification/occurrence.json')
    by={}
    for x,r in src['index'].items():
        f=p.dest/x
        assert sha(f)==r['sha']
        for q in p.read(f):
            i=q['a'],q['i'],q['producer'],q['slot']
            assert i not in by
            by[i]=q
    shadow=p.closed()
    data=[]
    for q in p.st.unpack_union():
        if q['a'] not in ('test','rep') or q['producer'] not in p.st.PLAY:continue
        tag=q['a'],q['i'],q['producer'],q['slot']
        r=by.pop(tag)
        assert r['pv']==q['pv']
        y=q['labels'][0]
        observed=y is not None and y['mate'] is None
        z,w,h=r['values'][:3]
        low,high=sorted((w[0],h[0]))
        assert low<=z[0]<=high
        assert z[0]==min(high,max(low,q['cp']*(-1)**len(q['pv'])))
        u=r['values'][3] if observed else None
        event=dict(tag=tag,pop=q['a'],producer=q['producer'],slot=q['slot'],pv=q['pv'],calls=q['count'],values=r['values'],
            label=y,known=observed,static=q['cp'],reach=z[1]>0,alive=(low<high),
            tipChange=any(t[3][0]!=z[3][0] for t in (h,w)),lineChange=any(t[3]!=z[3] for t in (h,w)),onPV=z[3]==q['pv'],
            noisy=observed and y['noisy'],quiet=observed and y['quiet'])
        if observed:
            assert min(high,max(low,y['cp']*(-1)**len(q['pv'])))==u[0]
            event.update(shift=u[0]-z[0],changed=u[0]!=z[0],tip=u[3][0]!=z[3][0],
                     variation=u[3]!=z[3],severe=abs(q['cp']-y['cp'])>=100,
                     strict=u[0]!=z[0] and u[3][0]!=z[3][0])
            if tag in shadow:
                a=shadow[tag]
                k=p.movers.index(q['producer'])
                best=max((g[k] for s,g in a['branches'].items() if s!='.'),default=-32000)
                event['local']=max(best,q['cp'])!=max(best,y['cp'])
                assert event['local'] or not event['changed']
        data.append(event)
    assert not by and sum(v['calls'] for v in data)==src['events']
    return data
def statsFor(z):
    if not z:return dict(n=0)
    people={(q['pop'],q['tag'][1]) for q in z}
    info=[q for q in z if q['known']]
    total=sum(q['calls'] for q in z)
    d=dict(n=len(z),roots=len(people),populationCalls=total,labels=len(info))
    for k in 'alive reach onPV tipChange lineChange known'.split():
        d[k]=sum(q[k] for q in z);d[k+'Weight']=sum(q[k]*q['calls'] for q in z)/total
    if info:
        denom=sum(q['calls'] for q in info)
        for k in 'changed tip strict variation severe'.split():
            d[k]=sum(q[k] for q in info);d[k+'Weight']=sum(q[k]*q['calls'] for q in info)/denom
        d.update(changedRoots=len({(q['pop'],q['tag'][1]) for q in info if q['changed']}),
           localAdmitted=sum('local' in q for q in info),localChanged=sum(q.get('local',False) for q in info),
           activeLocal=sum(q['changed'] for q in info if 'local' in q),
           severeChanged=sum(q['changed'] and q['severe'] for q in info),
           maxChange=max(abs(q['shift']) for q in info),absolute=sum(abs(q['shift']) for q in info))
    return d
def partition(z):
    return {k:statsFor(t) for k,t in {
        'all':z,'test':[v for v in z if v['pop']=='test'],'rep':[v for v in z if v['pop']=='rep'],
        'initial':[v for v in z if v['slot']==0],'later':[v for v in z if v['slot']==1],
        'end':[v for v in z if v['slot']==2],
        'capture+':[v for v in z if v['noisy'] and v['slot']<2],
        'capture0':[v for v in z if v['noisy'] and v['slot']==2],
        'quiet+':[v for v in z if v['quiet'] and v['slot']<2],
        'quiet0':[v for v in z if v['quiet'] and v['slot']==2],
        'onPV':[v for v in z if v['onPV']],'offPV':[v for v in z if not v['onPV']]
        }.items()}
def main():
    pin(0);guard(False)
    z=source()
    by={'both':partition(z),**{k:partition(v) for k,v in groups(z,lambda q:q['producer']).items()}}
    changes=[v for v in z if v.get('changed') or v.get('tip')]
    by.update(adverse=sorted(changes,key=lambda y:-abs(y['shift'])),examples=[s for s in z if s['tag'] in
                    [('test',190,'Neural',0),('rep',190,'H',0)]])
    publish('projection.json',by)
    for k in ('both',*p.st.PLAY):
        print(k,[(a,v['n'],v.get('alive',0),v.get('labels',0),v.get('changed',0),v.get('tip',0)) for a,v in by[k].items() if a in ('all','end','onPV')])
    print('PASS unique decisions and exact occurrence bounds',len(z))
if __name__=='__main__':main()
