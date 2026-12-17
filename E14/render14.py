from contest import *
from features import names
from probe import groups
pin(10)
def panel(r):
 return dict(path=r['path'],x=r['x'],tests={m:{k:dict(move=t['move'],iters=[[i['d'],i['score'],i['kind'],' '.join(i['pv'])] for i in t['iters']]) for k,t in d.items() if k!='work'} for m,d in r['tests'].items()},labels=r['labels'],force=r.get('force'),cont=r.get('continuations'),meta=r.get('meta'))
def render():
 out={}
 for n in series:
    h=get('results/'+n+'.json');c=get('config/'+n+'-0.json')
    g=loadset(n)
    out[n]=dict(**h,limits=' '.join(c['limits']),games=[[v['index'],v['white']=='Janus',v['score'],v['reason'],v['start'],' '.join(v['moves'])] for v in g])
 analyses={p.stem:panel(json.load(open(p))) for f in ['example','probe'] for p in sorted((root14/f).glob('*.json'))}
 weights={m:v['w'] for m,v in data('models.json').items() if m in ('B','C','D')}
 weights.update(A=weights['B'],K=weights['D'][:4]+[0]*14,H=weights['D'])
 for k,(i,j) in groups.items():weights[k]=[0 if i<=a<j else v for a,v in enumerate(weights['D'])]
 costs={}
 for file in ('bench','safe'):
    rows=[list(map(int,t.split())) for t in (root14/(file+'.log')).read_text().splitlines()[1:]]
    costs[file]=[st.median(t/n for _,k,n,s,t in rows if k==m) for m in [7,8,13,9,14,15,16,17,18,19,20,21,22,23]]
 db=dict(comp=out,positions=analyses,features=names,weights=weights,costs=costs,timing=get('time.json'),old=get('previous.json'),
         summary={a:get(a+'Summary.json') for a in ['main','second']})
 page=(root14/'template.in').read_text(encoding='utf8').replace('__ARCHIVE__',json.dumps(db,separators=(',',':')).replace('</','<\\/')).encode()
 path=root14/'Explorer.html'
 if 'verify' in sys.argv:assert path.read_bytes()==page
 else:path.write_bytes(page)
 print('archive bytes',len(page))
if __name__=='__main__':render()
