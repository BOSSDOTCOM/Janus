"""Economic and learning diagnostics, all descriptive."""
from train15 import *
from contrasts import obs,pos,loss,estimate
from features import names
def pricing():
 fit=read('training/fit.json');sel=read('training/selection.json')
 z={}
 for k in 'RT':
    rows=[read(f'label/{i:04}.json') for i in sel[k]]
    keep=[r for r in rows if abs(tg(r))>=12 and tg(r)*(r['early'][r['moves'][0]]['cp']-r['early'][r['moves'][1]]['cp'])>0]
    z[k]=dict(n=len(keep),density={q:dict(zip(names,[sum(v!=0 for v in a) for a in zip(*(r[q] for r in keep))])) for q in 'FB'},
        budgets=[sum(v['n'] for r in rows for v in r[u].values()) for u in ('early','teacher')])
    for q in 'FB':
        assert fit[q+k]['used']==len(keep)
        z[k][q]=[sum((tg(r)*dot(w,r[q]))>0 for r in keep) for w in [prior,fit[q+k]['w']]]
 return z
def verify_outside(a):
 rows=obs(a)
 cases=read('results/'+a+'.json')['cases']
 z={}
 for k in 'FT BT BR FR Flip'.split():
    split={}
    for q,filt in [('all',lambda c:True),('outside',lambda c:not c['applicable']),('inside',lambda c:c['applicable'])]:
        x=[]
        for r,c in zip(rows,cases):
            if filt(c):x.append(loss(r,pos(r,'H',3))-loss(r,pos(r,k,3)))
        split[q]=dict(n=len(x),estimate=estimate(x),helps=sum(t>=25 for t in x),harms=sum(t<=-25 for t in x))
    z[k]=split
 return z
def stability(a):
 rows=obs(a)
 z={}
 for m in 'HKC':
    tr=[]
    for r in rows:
        for suffix in ['','2']:
            x=r['q'][m]['lo'+suffix];y=r['q'][m]['hi'+suffix]
            it=x['iters'][-1];iy=y['iters'][-1]
            d=loss(r,x['move'])-loss(r,y['move'])
            tr.append((iy['d']>it['d'],y['move']!=x['move'],d>=25,d<=-25))
    tags=['deeper','change','help','harm']
    z[m]={t:sum(q[i] for q in tr) for i,t in enumerate(tags)}
    z[m]['change_without_gain_depth']=sum(q[1] and not q[0] for q in tr)
    fn=lambda k:[r['q'][m][k]['wall'] for r in rows]
    z[m]['ms']={k:[st.median(fn(k)),max(fn(k))] for k in '3456'}
 return z
def main():
 z=dict(fit=pricing(),l1=verify_outside('l1'),l2=verify_outside('l2'),m1=stability('m1'),m2=stability('m2'))
 put('check/sensitivity.json',z)
 print(z['fit'])
if __name__=='__main__':main()
