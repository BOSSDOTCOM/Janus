"""Post-lock review of survey accounting only. Keep original five-ms exception list and all answers."""
from core import *
import inference as inf
def run():
 pin(0);outside=[];dt=[]
 def ordering(events):
    for j,e in enumerate(events):
        assert e['seq']==j and (j==0 or e['t']>=events[j-1]['t'])
        if e['event']!='answer':continue
        q=events[j-1];note=events[0]
        assert q['event']=='query' and (q['i'],q['move'],q['n'])==(e['i'],e['move'],e['n'])
        assert e['t']-q['t']+.001>=e['price']>=e['value']['ms']>0
        v=e['t']-q['t']-e['price'];dt.append(v)
        if v>=5:outside.append([note['a'],q,e,v,note['pi']])
 inf.book={a:book17(a) for a in 'abc'}
 inf.ordered=ordering
 inf.analyse()
 assert len(dt)==3630 and len(outside)==3
 summary=dict(calls=len(dt),residual=sum(dt),outliers=outside,weightedMs=sum(t[-2]/t[-1] for t in outside if t[1]['n']==60000))
 print('audit overhead',summary['residual'],[(t[0],t[1]['i'],t[1]['n'],t[-2]) for t in outside])
 put('results/timingExceptions.json',summary)
if __name__=='__main__':run()
