"""Survey estimates, fixed-model challenge and adversarial repetition. Never imported by players."""
from check17 import *
def analyse():
 s=read17('results/survey.json')
 m=read17('policy.json')
 Z={}
 for a in 'abc':
    raw=packed('time',a,'Axiom')[0]
    frame=read17('survey/frame.json')[a]
    assert sum(t['N'] for t in frame.values())==sum(bool(t['lo']) for t in raw)
    for k,desc in frame.items():
        key=a+'-'+k;N,mat=s['groups'][key]
        assert [v['id'] for v in mat]==desc['ids']
        vals=[]
        for z in mat:
            v=z.copy();i=v['id'];r=raw[i]
            ev=ledger(f'survey/{a}/{i}.jsonl');ordered(ev)
            assert ev[0]['pi']==len(mat)/N
            for b in ev:
                if b['event']=='answer':legal(b['value'],chess.Board(book[a][i]['fen']),b['move'])
            c=r['lo'];d=r['hi'] or [t['value'] for t in ev if t['event']=='answer' and t['n']==60000]
            t=c[0]['cp']-c[1]['cp'];u=d[0]['cp']-d[1]['cp']
            change=(any(j['mate']!=None for j in c)!=any(j['mate']!=None for j in d)) or abs(min(max(t,-125),125)-min(max(u,-125),125))>=35 or t*u<0 and abs(u)>=12
            assert int(change)==z['correction']
            score=r['proof'][0];pr=z['meanForecast']
            x=signals(r['r']['B'],c,r['r']['gap'],radius)
            assert x==score
            for name in ('Ridge','NoPrice','NoValue','NoConflict','Random','Margin','Conflict','Axiom'):
                y=int(rank(name,x,m,r['r']['game'])>=m['cut'][name])
                v[name+'buy']=y;v[name+'hit']=y*change
                v[name+'strong']=y*v['strong'];v[name+'price']=y*v['cost']
            assert v['Axiombuy']==v['paid']
            v['short']=(rank('NoConflict',x,m,'')-change)**2
            v['shortGain']=v['short']-v['brier']
            v['within']=int(v['flip'] and abs(t)<12)
            v['largeOnly']=int(v['big'] and not v['flip'])
            v['wastePaid']=v['paid']*(1-change)
            v['over']=v['cost']+.54
            v['priceImprove']=abs(v['over']-m['meanCost'])-abs(v['over']-r['proof'][2][2])
            v['originalError']=abs(v['over']-m['meanCost'])
            vals.append(v)
        Z[key]=(N,vals)
 def delta(y,x=None):
    # Ratio linearization for joint denominators. For ordinary means, constant denominator.
    total=sum(n for n,v in Z.values())
    def read(v,k):return v[k] if k else 1
    def totalof(k):return sum(n/len(v)*sum(read(u,k) for u in v) for n,v in Z.values())
    den=totalof(x);est=totalof(y)/den
    variance=sum(n*(n-len(v))*st.variance([u[y]-est*read(u,x) for u in v])/len(v) if n>len(v) else 0 for n,v in Z.values())
    d=1.96*math.sqrt(variance)/den
    return [est,est-d,est+d,totalof(y),den]
 notes={k:delta(k) for k in ['largeOnly','within','brierGain','short','shortGain','originalError','priceImprove','meanForecast']}
 assert max(abs(x-y) for x,y in zip(notes['brierGain'],s['summary']['all']['brierGain']))<1e-8
 for n,d in [('missedImportant','strong'),('wastePaid','paid'),('capturedCost','correctCost'),('boughtCorrect','correction'),('materialAtZero','close'),('priceImprove','originalError')]:
    notes[n+'/'+d]=delta(n,d)
 ranks={k:dict(buy=delta(k+'buy'),hit=delta(k+'hit','correction'),precision=delta(k+'hit',k+'buy'),serious=delta(k+'strong','strong'),tariff=delta(k+'price','cost')) for k in ['Axiom','Margin','Conflict','Random','Ridge','NoPrice','NoValue','NoConflict']}
 put('results/inference.json',dict(ratios=notes,rules=ranks))
 print('audited HT ratio',notes['brierGain'],notes['priceImprove/originalError'])
if __name__=='__main__':
 book={a:book17(a) for a in 'abc'};analyse()
