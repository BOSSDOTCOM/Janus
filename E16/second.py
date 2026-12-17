"""Independent gate and clock checks outside selection. No scheduler imports."""
from common16 import *
def audit():
 p=load('strict-policy.json')
 assert p['gate']==[3,2.5,1]
 out={}
 for a in 'abc':
    lessons={v['slot']:v for v in (json.load(open(f)) for f in (loc/'lessons'/a).glob('*.json')) if v.get('ok') and v['slot']<1000}
    w=load('partial/'+a+'.json')
    ts={}
    for rule in ['Axiom','Low','High','Instability','Ridge']:
        data=load('actions/'+a+rule+'.json')
        t=data['trace'];seen=set();remaining=data['cap'];debit=0;stops=0
        for i,v in enumerate(t):
            n=v['slot'];assert n not in seen;seen.add(n)
            raw=lessons[n]['old']
            scores=[sum(h*g for h,g in zip(w,q['x'])) for q in raw]
            urgency=[(10+abs(b['it']['score']-s))/(b['it']['n']+2000) for b,s in zip(raw,scores)]
            j=int(urgency[1]>urgency[0]);assert v['j']==j
            one,two=v['answers'][j],v['answers'][1-j]
            yes=rule in ['Instability','Ridge'] or (one['x'] is not None and abs(scores[j]-one['it']['score'])>=3)
            assert yes==v['want']
            assert (two is not None)==(yes and remaining-one['ms']>=p['unit'])
            assert remaining>=p['unit']
            stops+=int(yes and two is None)
            debit+=one['ms']+(two['ms'] if two else 0)
            remaining=data['cap']-v['elapsed']
        assert remaining<p['unit'] or len(seen)==len(lessons)
        assert abs(data['spent']-debit-data['overhead'])<1.e-5
        ts[rule]=[len(t),stops,remaining]
    out[a]=ts
 print('first branch, decisions and times',out)
 save('results/gatecheck.json',out)
if __name__=='__main__':audit()
