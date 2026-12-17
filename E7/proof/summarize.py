from collections import Counter
from csv import DictReader
from pathlib import Path
def read(name):
    with Path(name+'.csv').open() as f:
        return [{k:int(v) if k not in ('id','group') and v else v for k,v in row.items()} for row in DictReader(f)]

roots=read('decisions')
moves=read('replies')
s=Counter()
print('root,strictNull,strictWide,deltaLocalNull,deltaLocalWideSamePair,deltaWhole,wideBestDelta')
for r in roots:
    s['base']+=r['base']
    if not r['legal']:continue
    s['sites']+=1
    m=[a for a in moves if a['id']==r['id']]
    assert len(m)==r['legal']==len({a['key'] for a in m})
    for a in m:
        for col in ('fullVisits','nullVisits','wideVisits'):s[col]+=a[col]
        assert (a['exact']>=r['beta'])==(a['thresholdScore']>=r['beta'])==(a['wideScore']>=r['beta'])
    good=[a for a in m if a['exact']>=r['beta']]
    assert len(good)==r['success'] and any(a['key']==r['actualCut'] for a in good)
    s['multiple']+=len(good)>1
    s['success']+=len(good)
    s['differentWindowVisits']+=sum(a['wideVisits']!=a['nullVisits'] for a in good)
    s['wideMore']+=sum(a['wideVisits']>a['nullVisits'] for a in good)
    s['tiedMax']+=sum(a['exact']==r['highest'] for a in good)>1
    def pair(field):
        return min(good,key=lambda a:(-a['exact'],a[field],a['key'])),min(good,key=lambda a:(a[field],a['key']))
    t,c=pair('nullVisits')
    assert (t['key'],t['exact'],t['nullVisits'])==(r['top'],r['highest'],r['highLocal'])
    assert (c['key'],c['exact'],c['nullVisits'])==(r['cheap'],r['value'],r['cheapLocal'])
    h,l=pair('wideVisits')
    gap=t['nullVisits']-c['nullVisits']
    wg=h['wideVisits']-l['wideVisits']
    matched=t['wideVisits']-c['wideVisits']
    whole=r['highWhole']-r['cheapWhole']
    for k in ('highWhole','cheapWhole','highLocal','cheapLocal'):s[k]+=r[k]
    s['strictNull']+=gap>0
    s['strictWide']+=wg>0
    s['wideHigh']+=h['wideVisits']
    s['wideCheap']+=l['wideVisits']
    s['matchedWide']+=matched
    s['wholeWin']+=whole>0
    s['wholeLoss']+=whole<0
    s['cascade']+=whole!=matched
    s['choiceChange']+=c['key']!=l['key']
    print(r['id'],int(gap>0),int(wg>0),gap,matched,whole,wg,sep=',')
print('roots',len(roots),'moves',len(moves),s)
print('total',sum(s[k] for k in ('fullVisits','nullVisits','wideVisits','highWhole','cheapWhole','base')))
