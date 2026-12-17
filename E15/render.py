from core15 import *
from contrasts import obs
from features import names
from score import frozen,learned
def line(q):
 t=q['iters'][-1]
 return [q['move'],t['score'],t['kind'],t['d'],q['wall'],t['pv']]
def case(x,r,i,arm):
 return dict(path=x['moves'],id=arm+' '+str(i),game=x['game'][:12],q={m:{k:line(v) for k,v in u.items() if k!='work'} for m,u in r['q'].items() if m!='D'},
     forced={k:{u:[v['cp'],v['pv'][:8]] for u,v in y['forced'].items()} for k,y in r['labels'].items()})
def html():
 proc={}
 for k in frozen[2:]+learned:
    t=read('results/'+k+'.json')
    proc[k]={j:t[j] for j in ['wdl','hist','p','n','interval','elo','eloCI','ends','z','scores']}
    proc[k]['clock']=read('config/'+k+'-0.json')['limits'][0]
 mc=[];lc=[];means={}
 for a in ('m1','m2','l1','l2'):
    src=sample(a);report=read('results/'+a+'.json');means[a]=report['modes']
    for i,r in enumerate(obs(a)):
        v=case(src[i],r,i,a)
        if a[0]=='m':
            v['effect']=report['paths'][i];mc.append(v)
        else:
            v['pred']=report['cases'][i]
            if 'B' in r['pair']:
                v['B']=r['pair']['B'];v['base']=[line(y) for y in r['pair']['a']]
                v['replayed']=[line(y) for y in r['forced']['BT']]
            lc.append(v)
 obj=dict(proc=proc,mechanism=mc,learning=lc,means=means,weights=read('weights.json'),features=names)
 page=(here/'view.in').read_text(encoding='utf8').replace('__DATA__',json.dumps(obj,separators=(',',':')).replace('</','<\\/')).encode()
 dest=here/'Explorer.html'
 if 'verify' in sys.argv:assert dest.read_bytes()==page
 else:dest.write_bytes(page)
 print('Explorer bytes',len(page))
if __name__=='__main__':html()
