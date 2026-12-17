"""Auxiliary paired exposure accounting on recorded times, never a playing-strength test."""
from evidence20 import *
import advice20 as hint
METHODS=('H','Neural')
def regions(ready,H,N,fixed):
    # Cumulative mass below the clock reading, including strict boundary rule in the point test.
    def cumulative(v):
        if fixed:return int(v>16)
        if v<=1:return 0.
        return min(1.,math.log2(v)/6)
    both=cumulative(max(H,N,ready))
    one=cumulative(max(ready,min(H,N)))
    absent=cumulative(ready)
    u=dict(neither=one-absent,Honly=(both-one)*(H<N),Nonly=(both-one)*(N<H),both=1-both,absent=absent)
    assert min(u.values())>=0 and abs(sum(u.values())-1)<1e-10
    return u
def independent(a,t,r,fixed):
    # Rebuild the state profile by splitting the budget axis at every event.
    def event(x,b):
        if x<a[b]:return None
        return 1 if x>=a[b]+t[b] else 0
    breaks=sorted(set([1,64]+[y for i in range(2) for y in [a[i],a[i]+t[i]] if 1<y<64]))
    parts=[(math.sqrt(k*j),math.log(j/k)/math.log(64)) for k,j in zip(breaks,breaks[1:])]
    if fixed:parts=[(16.,1.)]
    avail=diff=cross=0.
    for x,mass in parts:
        v=[event(x,b) for b in [0,1]]
        if None in v:continue
        avail+=mass
        cross+=mass*(v[0]!=v[1])
        diff+=mass*sum((2*j-1)*r[j]*(1-v[j]) for j in range(2))
    return avail,cross,diff
def terms(a,t,r,fixed):
    p,q=[i+j for i,j in zip(a,t)]
    alpha=regions(max(a),p,q,fixed)
    h,n,b=[alpha[k] for k in ('Honly','Nonly','neither')]
    c=1-alpha['absent']
    dueH=h*r[1];dueN=-n*r[0]
    dueBoth=b*(r[1]-r[0])
    total=dueH+dueN+dueBoth
    u=independent(a,t,r,fixed)
    assert all(abs(s-x)<1.e-9 for s,x in zip(u,[c,h+n,total],strict=True))
    return dict(coverage=c,completeGap=h+n,**alpha,fallback=dueBoth,earlierH=dueH,earlierN=dueN,net=total,
            slowerOptimal=h*(not r[1])+n*(not r[0]),Hgap=(b+n)*r[0],Ngap=(b+h)*r[1])
def one(z,who,variant,free,fixed):
    td=z['arms'][who]
    def at(a):return stats.mean(a) if variant<0 else a[variant]
    a=[at(z['advised'][k]['ns'])/1e6 for k in METHODS]
    t=[at(td[k]['trial'])/1e6 for k in METHODS]
    r=[min(300,td[k]['gap']) for k in METHODS]
    assert min(r)>=0
    if free:a=[0.,0.];r=[r[METHODS.index(who)]]*2
    u=terms(a,t,r,fixed)
    v=terms(a,t,[int(x>0) for x in r],fixed)
    assert abs(v['earlierH']-v['earlierN']+v['slowerOptimal']-v['completeGap'])<1.e-10
    if free:assert u['fallback']==0
    return dict(i=z['i'],t=t,prior=a,loss=r,cp=u,miss=v)
def summarize(slice0,who,variant,free,fixed):
    rows=[one(v,who,variant,free,fixed) for v in slice0 if variant<0 or v['again']]
    if not rows:return {'roots':0}
    def avg(q):return {k:mean(v[q][k] for v in rows) for k in rows[0][q]}
    u=avg('cp');v=avg('miss')
    def cond(o):return o['net']/u['coverage'] if u['coverage'] else None
    cases={}
    for k,f in [('earlierH',1),('earlierN',-1),('fallback',1),('fallback',-1),('slowerOptimal',1)]:
        pick=max(rows,key=lambda w:f*w['cp'][k])
        if f*pick['cp'][k]>0:cases[k+str(f)]=pick
    return dict(roots=len(rows),cp=u,miss=v,conditionalCP=cond(u),conditionalMiss=cond(v),cases=cases)
def fixtures():
    q=terms([16,2],[7,14],[0,50],True)
    assert q['coverage']==q['Nonly']==q['slowerOptimal']==1 and q['net']==0
    q=terms([16.0001,1],[3,1],[50,33],True);assert q['coverage']==0
    q=terms([1,2],[3,6],[7,13],False)
    assert abs(q['net']-(6+13)/6)<1.e-8 and abs(q['coverage']-5/6)<1.e-8
    r=random.Random(511919)
    for _ in range(2048):
        for b in (False,True):terms([r.random()*20 for j in range(2)],[r.random()*36 for j in range(2)],[r.randrange(301) for j in range(2)],b)
def run(dev):
    pin(0);guard(dev)
    fixtures();ret={}
    for a in ['choice'] if dev else ['test','rep']:
        table=ret[a]={}
        rows=[z for z in hint.unpack(a,0) if z['d']==4]
        assert len(rows)==(8 if dev else 200)
        for k in METHODS:
            result=table[k]={}
            for mode,free in [('paid',False),('unpaidCommon',True)]:
                p=result[mode]={}
                for name,fixed in [('point16',True),('log1to64',False)]:
                    y=p[name]={}
                    for t,v in [('average',-1),('forward',0),('reverse',1)]:
                        y[t]=summarize(rows,k,v,free,fixed)
        print('PASS',a,'deadline identity',len(rows),'D4 roots',flush=True)
    publish('deadlines.json',ret,dev)
if __name__=='__main__':run('trial' in sys.argv)
