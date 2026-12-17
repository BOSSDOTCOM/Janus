"""Offline aggregation from raw registered files. Never launches an engine."""
from plan import *
from report import gameset
from statistics import mean,median
from collections import Counter
from statistics12 import interval
def matches():
 out={}
 for folder in ['pilot','matches']:
    for p in sorted((root/'E12'/folder).glob('*/run.json')):
        if p.parent.name=='wall':continue  # separate preregistration
        a,g=gameset(p.parent)
        a['byColor']=[sum(t['score'] for t in g if (t['white']=='Janus')==white)/a['n'] for white in [True,False]]
        a['plies']=sum(len(t['moves'])-t['start'] for t in g)
        a['familyScores']={k:[z['score'] for z in g if z['family']==k] for k in sorted({t['family'] for t in g})}
        a['byImbalance']={}
        book=json.load(open(root/'E12/openings.json'))['records_selected']
        for bal in [True,False]:
            s=[z['score'] for z in g if (book[z['index']]['material']==0)==bal]
            if s:a['byImbalance'][str(bal)]=[len(s),mean(s)]
        if p.parent.name in ['mirror','invert']:
            assert all(x['moves']==y['moves'] for x,y in zip(g[::2],g[1::2]))
        out[p.parent.name]=a
        print(p.parent.name,a['wdl'],a['penta'],a['ends'])
 return out
def probes():
 z=[json.loads(l) for l in open(root/'E12/probes.jsonl')]
 labels=json.load(open(root/'E12/labels.json'))
 groups={}
 for r in z:
    assert r['iters'][-1]['pv'][0]==r['move']
    choices=labels[str(r['i'])]['choices']
    r['loss']=max(x[1] for x in choices.values())-choices[r['move']][1]
    groups.setdefault((r['stage'],r['method']),{})[r['i'],r['rep']]=r
 out={}
 for (s,m),g in groups.items():
    base=groups[s,'On']
    def get(k):return g[k]['iters'][-1]
    def ref(k):return base[k]['iters'][-1]
    keys=sorted(k for k in g if k[1]<2)
    final=[g[k] for k in g if k[1]==2]
    if s!='time':
        assert all(get(k)['pv']==get((k[0],2))['pv'] and get(k)['n']==get((k[0],2))['n'] for k in keys)
    if s=='depth' and m!='Material':
        assert all(get(k)['score']==ref(k)['score'] for k in keys)
    assert len(keys)==44
    res=dict(calls=len(keys),wall=mean(g[k]['wall'] for k in keys),median=median(g[k]['wall'] for k in keys),
             completeNodes=mean(get(k)['n'] for k in keys),depth=mean(get(k)['d'] for k in keys),
             depths=dict(Counter(get(k)['d'] for k in keys)),changed=sum(get(k)['pv'][0]!=ref(k)['pv'][0] for k in keys),
             lineChange=sum(get(k)['pv']!=ref(k)['pv'] for k in keys),
             stable=sum(get(k)['pv'][0]==g[k]['iters'][-2]['pv'][0] for k in keys if len(g[k]['iters'])>=2),
             deeper=sum(get(k)['d']>ref(k)['d'] for k in keys),shallower=sum(get(k)['d']<ref(k)['d'] for k in keys),
             reference=sum(g[k]['move']==labels[str(k[0])]['reference'][0] for k in keys),
             severe=sum(g[k]['loss']>=200 for k in keys),medianLoss=median(g[k]['loss'] for k in keys),
             meanCappedLoss=mean(min(500,g[k]['loss']) for k in keys),
             repeatChange=sum(g[i,0]['move']!=g[i,1]['move'] for i in range(170,192)))
    if final:
        for t in ['evals','qnodes','probes','writes','hits','replay','retries','completed','total','worker','table','fallback','us']:
            res[t]=mean(x[t] for x in final)
        res['abandon']=1-res['completed']/res['total']
    if s=='depth':
        diff=[sum(g[i,r]['wall']-base[i,r]['wall'] for r in range(2))/2 for i in range(170,192)]
        res['deltaMsCI']=interval(diff)
        res['extreme']=[min(diff),max(diff)]
    out[s+m]=res
    print(s,m,*[round(res[k],3) for k in ['wall','depth','changed','deeper','shallower','meanCappedLoss']])
 return out
if __name__=='__main__':
 data=dict(matches=matches(),probes=probes())
 payload=json.dumps(data,indent=1,sort_keys=True).encode()
 f=root/'E12/summary.json'
 if f.exists():assert payload==f.read_bytes()
 else:f.write_bytes(payload)
