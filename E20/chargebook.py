"""Summaries of actual physical prices, independently cross-checked against every claimant.
Elapsed clocks are not CPU cycles. All rates have explicit denominators.
"""
import invoice20 as iv
from util20 import *
import zlib
def check_dt(r):
    return iv.hours(r['begin'],r['end'])
def source():
    m=obj('data/months.json')
    t=sum(z['seconds'] for z in m)
    r=obj('data/reservoir.json')['seconds'];s=obj('checks/reserved.json')['reservation']
    b=obj('contract.json')['indexReserve']
    return dict(months=len(m),sourceBytes=sum(z['bytes'] for z in m),games=sum(z['read'] for z in m),accepted=sum(z['n'] for z in m),
       prefixSecs=t,readPerSec=sum(z['read'] for z in m)/t,searchSecs=r,reserveSecs=s,physical=t+r+s,extraReserve=b,indexDebit=t+r+s+b)
def span(rows,k='started',j='ended'):
    return iv.hours(min(q[k] for q in rows),max(q[j] for q in rows))
def detail(a):
    q=iv.load(iv.records/(a+'.json'))
    first=obj('derived/'+a+'.json');st=first['derived'];paid=q['charges']
    assert q['eligible']==st['accepted'] and q['games']==obj('corpora/'+a+'.json')['games']
    assert abs(q['blockSeconds']-first['acquire'])<1.e-5
    assert paid==first['count'] and st['n']==paid['n']
    alt=obj('verification/mailbox/'+a+'.json');hits=alt['stats']['frequency']
    assert len(hits)==768
    assert alt['train']==first['hashes']['train'] and alt['labels']==first['paid'] and len(alt['train'])==64
    views=[x+hits[((i+384)%768)^56] for i,x in enumerate(hits)]
    assert sum(views)==2*sum(hits)
    tags=st['accepted_black_imbalance_end_open_contrary']
    return dict(q,transitions=st['moves'],checks=st['checks'],captures=st['captures'],promotions=st['promotions'],
        contrary=st['contrary'],black=tags[0],unbalanced=tags[1],late=tags[2],dense=tags[3],opposed=tags[4],
        active=sum(hits),unused=sum(x==0 for x in views),rare=sum(0<x<50 for x in views),
        maxViews=max(views),usedTrain=first['hashes']['train'],mbNonzero=sum(x>0 for x in hits),acceptedBytes=104*q['eligible'])
def combined(z):
    add=lambda k:sum(x[k] for x in z)
    ai=lambda k:sum(x['charges'][k] for x in z)
    n=ai('n');b=add('debit');span0=span(z)
    data=dict(n=n,readGames=add('games'),blocks=add('blocks'),segments=add('segments'),bytes=add('bytes'),
        occupied=b,blockSeconds=add('blockSeconds'),resumed=add('resumedSeconds'),window=span0,
        requestsPerS=n/b,answeredPerS=(n-ai('missing'))/b,acceptedPerS=add('eligible')/b,acceptedPerWall=add('eligible')/span0,
        nominal=add('nominalNodes'),reported=ai('reported'),queryS=ai('query_us')*1.e-6,missing=ai('missing'),mates=ai('mates'))
    for k in ('transitions','checks','captures','promotions','contrary','eligible','black','unbalanced','late','dense','opposed','active','acceptedBytes'):data[k]=add(k)
    return data
def games(folder):
    z=[obj(g) for g in sorted((R/folder/'games').glob('*/checked.json'))]
    n=len(obj(folder+'/schedule.json'))
    assert len(z)==5*n
    for r in z:assert abs(iv.hours(r['start'],r['end'])-r['seconds'])<1
    k=20*sum(len(q['bundles']) for q in z)
    return dict(games=k,lanes=len(z),laneS=sum(q['seconds'] for q in z),wallSpan=span(z,'start','end'),
                starts=min(q['start'] for q in z),ends=max(q['end'] for q in z))
def pilot():
    pin(0)
    z=[detail(a) for a in ['sel','pilot0','pilot1']]
    fits=[obj(q) for q in sorted((R/'pilot').glob('*/done.json'))]
    book=dict(source=source(),development=combined(z),raw=z,fitCount=len(fits),fits=sum(v['seconds'] for v in fits),
       trainingWall=obj('pilot/runtime.json')['elapsed'],clockQualification=games('qualification'),
       preparation=sum(obj('checks/'+x['a']+'-cost.json')['auditAndReplay'] for x in z),
       queries=sum(obj(f"checks/teacher-{x['a']}.json")['seconds'] for x in z),backward=obj('backward.json')['spent'])
    points={}
    for f in ['pilot0','pilot1']:
        rate=obj('pilot/rates.json')['N64']
        data=next(row for row in z if row['a']==f)
        def fit(d):
            return next(y for y in fits if y['name']=='N64' and y['rate']==rate and y['div']==d and y['a']==f and y['mode']!='shuffle')
        base=fit(1);rows=base['records']
        assert rows[-1]['epoch']==12
        development=[]
        for d in [16,4,1]:
            q=fit(d)
            development.append(dict(n=q['examples'],quiet=q['pred']['quiet']['mse'],all=q['pred']['all']['mse'],fit=q['seconds']))
        pen=base['6']['quiet']['mse']-base['pred']['quiet']['mse']
        t=sum(r['opt_s'] for r in rows[6:])
        points[f]=dict(epochs=[dict(j=j,w=base[g]['quiet']['mse'],all=base[g]['all']['mse'],cumulative=r['seconds'],mae=base[g]['mae']) for j,g,r in [(1,'1',rows[0]),(6,'6',rows[5]),(12,'pred',rows[11])]],
           optSeconds6to12=t,repeatedImprovement=pen,perOptimizerSecond=pen/t,unique=development,
           newImprovement=development[1]['quiet']-development[2]['quiet'],newPerPosition=(development[1]['quiet']-development[2]['quiet'])/(development[2]['n']-development[1]['n']),
           window=data['debit'])
    book.update(marginal=points)
    put('verification/price-dev.json',book)
    print('PASS dev',book['development']['n'],book['source']['indexDebit'],book['clockQualification'],flush=True)
def claim(a,base):
    v=obj(f'fits/{a}/derivation.json')
    q=detail(a)
    assert 0<v['seconds']<=v['elapsed'] and abs(iv.hours(v['start'],v['end'])-v['elapsed'])<1.
    assert v['collection']['totals']==q['charges']
    common=base+q['debit']+v['elapsed']
    rules=obj('contract.json')
    assert common+rules['headroom']<=rules['limit']
    x=dict(q,prep=v['elapsed'],convert=v['seconds'],prepBegin=v['start'],prepEnd=v['end'],claimCommon=common,
           probe=obj(f'verification/mailbox/{a}.cost')['seconds'],fits={})
    for k in ('Neural','Additive','MatchedLinear'):
        path=R/'fits'/a/k
        r=obj(path/'done.json');t=r['fitSeconds']
        assert abs(check_dt(r)-t)<1 and abs(r['debit']-common-t)<1.e-5
        assert r['input']==q['usedTrain'] and r['examples']==q['eligible']
        assert r['begin']>=v['end']
        assert r['design']==sha(R/'lock-design.json') and sha(path/'model.jn')==r['sha']
        assert r['name']==rules[k]['name'] and r['rate']==rules[k]['setting']
        assert t>=r['seconds'] and t>0
        assert r['trainers']==rules['trainers']
        if k!='MatchedLinear':assert r['debit']<=rules['limit']
        assert sha(path/'reference.bin')==r['float']
        if k=='Neural':
            assert hashlib.sha256(zlib.decompress((path/'adam.z').read_bytes())).hexdigest()==r['state']
            assert r['seed']==rules['seeds'][a]
            assert [s['epoch'] for s in r['records']]==list(range(1,13))
            steps=12
            opt=sum(y['opt_s'] for y in r['records'])
            assert t>=opt>0
        else:
            assert r['seed']==0
            steps=int(r['records'][-1][0])
            assert steps<=r['steps']==32
            opt=None
        passes=steps*q['eligible']
        h=x['fits'][k]=dict(begin=r['begin'],end=r['end'],fit=t,innerSeconds=r['seconds'],passes=steps,
              processed=passes,onlyOptimizer=opt,fitRate=passes/t,optimizerRate=passes/opt if opt else None,
              charge=common+t,headroom=rules['limit']-common-t,modelBytes=r['bytes'],usefulRate=q['eligible']/(common+t))
        if opt:
            rec=r['records'][-1]
            h.update(deadSide=rec['low'],saturated=rec['high'],gradient=rec['grad'],trainingLoss=rec['loss'])
    return x
def account():
    pin(0)
    src=source()
    rows=[claim(a,src['indexDebit']) for a in iv.subjects()]
    c=combined(rows);q=sum(v['prep'] for v in rows)
    per={}
    for k in rows[0]['fits']:
        z=[u['fits'][k] for u in rows]
        s=sum(v['fit'] for v in z);cost=sum(v['charge'] for v in z)
        per[k]=dict(seconds=s,charge=cost,maxCharge=max(v['charge'] for v in z),minCharge=min(v['charge'] for v in z),
            start=min(v['begin'] for v in z),end=max(v['end'] for v in z),
            processed=sum(v['processed'] for v in z),rate=sum(v['processed'] for v in z)/s,wholeRate=c['eligible']/cost,
            optimizerTime=sum(v['onlyOptimizer'] or 0 for v in z) or None)
    jobs=src['physical']+c['occupied']+q+sum(t['seconds'] for t in per.values())
    z=dict(source=src,acquisition=c,preparation=q,conversion=sum(v['convert'] for v in rows),
           physicalLedger=jobs,mailboxCheck=sum(v['probe'] for v in rows),
           prepareToExport=iv.hours(min(t['prepBegin'] for t in rows),max(t['end'] for t in per.values())),
           usableFraction=c['eligible']/c['n'],per=per,corpora=rows)
    put('verification/price-main.json',z)
    print('PASS 72 players with matching training records',c['n'],round(jobs,1),'occupied seconds',flush=True)
if __name__=='__main__':
    for name in sys.argv[1:]:globals()[name]()
