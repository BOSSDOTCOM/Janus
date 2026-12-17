from train15 import *
from build15 import emit,compile_one
def change():
 # One editable coefficient. Select by smallest absolute change, then coordinate order.
 rows=[read(f'dev/{i:04}.json') for i in range(80)]
 print('eligible',sum(map(eligible,rows)))
 for i,z in enumerate(rows):
    if not eligible(z) or tg(z)>-30 or z['free3']['move']!=z['moves'][0]:continue
    proposals=[]
    for j,r in enumerate(radius):
        for step in range(-2*r,2*r+1):
            predicted=z['gap']+step*z['B'][j]
            if predicted<0:proposals.append((abs(step),j,step,predicted))
    if not proposals:continue
    _,j,step,pred=min(proposals)
    w=prior[:];w[j]+=step
    name='Preview'
    emit(base/'out/e15'/name,w);compile_one((name,False))
    with Client(here/'bin/Preview.exe') as c:
        paths=sample('pilot')
        t=[]
        for k,x in enumerate(rows):
            if 'moves' not in x:continue
            p=paths[k]['moves'];b=board(p)
            q=query(c,p,'depth 3')
            forced=[verifyline(c,b,p,m) for m in x['moves']]
            t.append(dict(i=k,free=q,forced=forced,predicted=dot(w,x['B'])))
    put('preview.json',dict(weights=w,index=i,coefficient=j,step=step,pred=pred,tests=t))
    print(i,z['moves'],tg(z),z['gap'],j,step,pred,next(a['free']['move'] for a in t if a['i']==i))
    return
 raise ValueError('no qualified witness')
if __name__=='__main__':change()
