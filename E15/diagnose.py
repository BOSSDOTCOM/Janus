"""Replay development, inspect forecast failures, count disagreement paths and conditional rates."""
from train15 import *
from contrasts import obs,pos,loss
from collections import Counter
from build15 import out,emit,compile_one
def preview():
 r=read('preview.json')
 emit(out/'Preview',r['weights'])
 compile_one(('Preview',False))
 paths=sample('pilot')
 totals=Counter()
 with Client(here/'bin/Preview.exe') as c:
    for t in r['tests']:
        i=t['i'];x=read(f'dev/{i:04}.json')
        path=paths[i]['moves']
        assert sig(query(c,path,'depth 3'))==sig(t['free'])
        for m,q in zip(x['moves'],t['forced']):
            assert sig(query(c,path,'depth 3 searchmoves '+m))==sig(q)
        old=x['free3']['move'];new=t['free']['move']
        totals['decisions']+=1
        if old!=new:
            totals['change']+=1
            if {old,new}==set(x['moves']):
                d=tg(x)*(-1 if new==x['moves'][1] else 1)
                totals['better' if d>=25 else 'worse' if d<=-25 else 'small']+=1
        totals['line']+=int(any(last(u)['pv']!=last(v)['pv'] for u,v in zip(x['a'],t['forced'])))
        totals['miss']+=int(t['predicted']<0 and new!=x['moves'][1])
 return totals
def labels(a):
 uns=Counter()
 for j,r in enumerate(obs(a)):
    for u in r['labels'].values():
        uns['free']+=1
        for move,t in u['forced'].items():
            uns['forced']+=1
            if t['mate']!=None:uns['mate']+=1
            assert t['pv'][0]==move
    if a[0]=='m':
        h,k=pos(r,'H',4),pos(r,'K',4)
        if h==k:continue
        z=r['labels']
        directions=[t['forced'][h]['cp']-t['forced'][k]['cp'] for t in z.values()]
        uns['rawSignFlip']+=int(directions[0]*directions[1]<0)
        uns['majorFlip']+=int(max(directions)>=25 and min(directions)<=-25)
        uns['candidateGains']+=int(pos(r,'K',5)==h)
        uns['unclear']+=int(abs(directions[1])<25)
    else:
        if pos(r,'BT',3)!=pos(r,'H',3):
            uns['changed']+=1
            for budget in ['4','hi']:
                uns['retained'+budget]+=int(pos(r,'BT',budget)==pos(r,'BT',3))
 return uns
def explain(a):
 r=read('results/'+a+'.json')
 rows=obs(a);src=sample(a);examples={}
 for i,(p,z) in enumerate(zip(r['cases' if a[0]=='l' else 'paths'],rows)):
    if a[0]=='m':
        for key in p['tags']:
            if key not in examples:examples[key]=[i,src[i]['fen'],p['moves'],p['loss']]
    elif p['applicable'] and p['pred']<0:
        success=p['switched'] and loss(z,p['a'])-loss(z,p['b'])>=25
        fail=p['actual']!=None and p['actual']>0 and p['reply']
        for k,v in dict(help=success,undo=fail,third=p['third'],damage=p['switched'] and loss(z,p['b'])-loss(z,p['a'])>=25).items():
            if v and k not in examples:
                examples[k]=[i,src[i]['fen'],p['old'],p['new'],p['gap'],p['pred'],p['actual'],loss(z,p['a']),loss(z,p['b']),
                             [last(t)['pv'] for t in z['pair']['a']+z['forced']['BT']]]
 return examples
if __name__=='__main__':
 result=dict(preview=preview())
 for a in ('m1','m2','l1','l2'):
    result[a]=dict(counts=labels(a),examples=explain(a))
 put('check/diagnose.json',result)
 print(result['preview'],[result[t]['counts'] for t in ('m1','m2','l1','l2')])
