"""Reprice the legal-interaction audit excluding the location of any matched training row.
The registered analysis always retains the full data.
"""
from evidence20 import *
import interaction20 as r
from collections import Counter
def direct():
    p=obj('results/exposure.json')
    q=unpack_result('rectangle-witnesses.z')
    exclude={(a,i) for a,i,kind,slot,fit,index,exact in p['diag'] if kind=='corner'}
    assert exclude=={('test',196)} and len(p['diag'])==2
    assert len(q)==400
    q=[w for w in q if (w['a'],w['i']) not in exclude]
    z=r.report(q)
    print('non-contact check',z['rectangles'],z['models']['Neural'])
    return z
def proof():
    # Tally all trained fit names explicitly, apart from the depth 3/4/5 free choices.
    p=obj('verification/ending/pairs.json')['rows']
    f=obj('measurement/ending.json')
    trace=obj('results/ending-explanations.json')
    assert len(f['fits'])==24 and len(p)==len(trace)==30
    prior=obj('results/endings.json')
    detail={}
    for k in ('Neural','H','Additive','MatchedLinear'):
        record=defaultdict(Counter)
        cases=[]
        for i,q in enumerate(p):
            assert trace[i]['i']==i
            alt=q['moves']
            role=str(q['group'][0])
            assert all(v['answer']==alt[j] for j,v in enumerate(q['roots']))
            gaps=[v[i][k] for u,v in f['gaps'].items()]
            can=sum(a>0>b for a,b in gaps)
            reverse=sum(b>0>a for a,b in gaps)
            tie=sum((a==0)+(b==0) for a,b in gaps)
            right=sum((a>0)+(b<0) for a,b in gaps)
            for slot in ['whole','same' if trace[i]['same'] else 'different',role]:
                record[slot].update(cases=1,cells=24,both=can,wrongBoth=reverse,correct=right,ties=tie)
            if trace[i]['same'] and k!='Neural':assert can==reverse==0
            if k=='MatchedLinear':assert can==reverse==0
            chosen=[]
            for d in range(3,6):
                moves=[s[k][1][d-1][-1][0] for s in f['history'][i]]
                ok=sum(m==v for m,v in zip(moves,alt))
                record['D'+str(d)].update(correct=ok,both=ok==2,third=sum(v not in alt for v in moves))
                chosen.append(moves)
            cases.append(dict(id=i,right=can,wrong=reverse,same=trace[i]['same'],f00=gaps[0],free=chosen))
        for role in ['0','1']:
            for field in ['correct','both','ties']:
                assert record[role][field]==sum(prior[role][k][fit][field] for fit in f['fits'])
        detail[k]=dict(all=record,cases=cases)
    return detail
if __name__=='__main__':
    pin(0)
    guard(False)
    publish('contacts-review.json',dict(noOverlap=direct(),certified=proof()))
