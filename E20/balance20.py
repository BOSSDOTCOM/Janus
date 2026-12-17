"""Reconcile recorded occupation, separating non-overlapping roles and other verification.
Bookkeeping, not a test of a strength hypothesis. Does not time any program.
"""
from util20 import *
from ast import literal_eval
import re

def seconds(a,b):
    return (dt.datetime.fromisoformat(b)-dt.datetime.fromisoformat(a)).total_seconds()

def core():
    pd=obj('verification/price-dev.json')
    md=obj('verification/physical-dev.json')
    main=obj('verification/price-main.json')
    mf=obj('verification/physical-full.json')
    assert pd['source']==main['source']
    assert pd['clockQualification']['laneS']==md['competition']['worker']
    r={'source':main['source']['physical'],'acquisition':main['acquisition']['occupied'],'prepare':main['preparation']}
    r.update({k:g['seconds'] for k,g in main['per'].items()})
    assert abs(sum(r.values())-main['physicalLedger'])<1.e-6
    dev={'pilot':pd['development']['occupied'],'prepare':pd['preparation'],'extraQueries':pd['queries'],
         'training':pd['fits'],'backward':pd['backward'],'games':md['competition']['worker'],'diagnostics':md['diagnostics']['seconds']}
    closed={'games':mf['competition']['worker'],'diagnostics':mf['diagnostics']['seconds']}
    panel=dict(development=dev,learning=r,play=closed)
    subtotal={k:math.fsum(v.values()) for k,v in panel.items()}
    sec=math.fsum(subtotal.values())
    for blob in [mf,md]:
        assert abs(blob['competition']['worker']-math.fsum(blob['competition']['lanes'].values()))<1.e-5
        assert abs(blob['diagnostics']['seconds']-math.fsum(z['seconds'] for z in blob['diagnostics']['groups'].values()))<1.e-5
    full=obj('lock-evidence.json')
    archived=Counter()
    for name in full['entries']:
        path=R/name
        group=name.split('/')[0] if '/' in name else 'other'
        archived[group]+=path.stat().st_size
    setup=[obj(f'verification/initial/block-{i}.json')['wall'] for i in range(6)]
    got=(R/'verification/witness.log').read_text(encoding='utf8')
    times,wall=re.findall(r'^occupied (\[.+\]) ([.0-9]+)\s*$',got,re.M)[0]
    lanes=literal_eval(times)
    witness=obj('verification/witness.json')
    assert [a for a,b,c in lanes]==list(range(5)) and not witness['differences']
    assert sum(b for a,b,c in lanes)==witness['totals']['moves']==2100497
    assert all(c<=float(wall)+.002 for a,b,c in lanes)
    checks={q['what']:q['elapsed'] for q in mf['models']['tasks']['verify']}
    assert all(q['attempts']==1 for q in mf['models']['tasks']['verify'])
    ver=dict(verificationMain=checks,mailboxExtraction=main['mailboxCheck'],setup=setup,
        historicalReplay=dict(lanes=lanes,span=float(wall),laneSeconds=math.fsum(c for a,b,c in lanes)))
    logged=math.fsum([sec,main['mailboxCheck'],ver['historicalReplay']['laneSeconds'],
                      *checks.values(),*setup])
    return dict(measured=panel,subtotals=subtotal,measuredSeconds=sec,
                measuredHours=sec/3600,verificationParts=ver,inclusiveTrackedSeconds=logged,
                sourceOnce=True,
                spans=dict(purchase=main['acquisition']['window'],throughExport=main['prepareToExport'],
                        games=mf['competition']['span'],includingDiagnostics=mf['collection']['span'],
                        fromMandateToSeal=seconds('2026-12-15T23:17:53+00:00',full['time'])),
                bytesByAccount=dict(sorted(archived.items())),bytes=sum(archived.values()),files=len(full['entries']))
if __name__=='__main__':
    pin(0)
    d=core()
    print('E20 occupied (separate roles)',d['subtotals'],'total seconds',d['measuredSeconds'])
    print('E20 verification parts',d['verificationParts'],'incl',d['inclusiveTrackedSeconds'])
    print('sealed bytes',d['bytes'],'protected',d['bytesByAccount']['protected'])
    put('results/balance.json',d)
