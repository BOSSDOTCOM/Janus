from base19 import *
from fractions import Fraction
import inspect
# Extract actual trajectory, without changing arithmetic.
ns=dict(vars(collect))
exec(inspect.getsource(collect.fit).replace('return w','return trace'),ns)
traced=ns['fit']
U=[j for j,r in enumerate(radius) if r>0]
def zero(x):return all(x[j]==0 for j in U)
def exact(rows):
 # independent integer normal form. residual has constant weight -1 for target.
 cols=list(zip(*(r['B']+[r['target']] for r in rows)))
 gram=[[sum(a*b for a,b in zip(cols[j],c)) for c in cols] for j in U]
 w=prior+[-1];trace=[]
 for _ in range(10):
    for j,col in zip(U,gram):
        r=radius[j];cross=sum(v*b for k,(v,b) in enumerate(zip(w,col)) if k!=j)
        def key(z):return (r*r*(col[j]*z*z+2*z*cross)+2025*(z-prior[j])**2,(z-w[j])%2)
        w[j]=min(range(prior[j]-2*r,prior[j]+2*r+1),key=key)
    trace.append(w[:-1])
 return trace
def deletion(data,expected):
 allrows=[z for z in data if z['ok']];keep=[z for z in allrows if not zero(z['B'])]
 assert keep
 off=sum((z['target']-dot(z['B'],prior))**2 for z in allrows if zero(z['B']))
 t=traced(allrows);assert t==traced(keep)==exact(keep) and t[-1]==expected
 # dot on the same complete set of recorded inputs
 assert all(dot(z['B'],expected)==dot(z['B'],t[-1]) for z in allrows)
 return dict(admit=len(allrows),dropped=len(allrows)-len(keep),offset=off,sweeps=t)
def historical():
 import train
 ids=rd('map.json');ws=rd('models.json')|{'H':prior}
 out={};ct=Counter();times=[];vs=[]
 for a in ids:
    for k in ['Shallow','Stable']+(['Deep'] if a in rd('selection.json')['long'] else []):
        rows,fs=train.records(a,k)
        for f in fs:
            name=k+str(f['deadline']//1000);sub=rows[:f['n']]
            assert f['w']==ws[ids[a][name]]
            data=[dict(B=z['r']['B'],ok=True,target=z['target']) for z in sub if z.get('ok')]
            out[a+name]=deletion(data,f['w'])
            if name=='Stable900':
                for z in sub:
                    if not z.get('ok'):continue
                    ct['n']+=1;r=z['r']
                    if any(r['B']):continue
                    u,v=[board(r['path']+b['it']['pv']) for b in r['old']]
                    ct['state' if u.epd()==v.epd() else 'placement' if u.board_fen()==v.board_fen() else 'distinct']+=1
            if name=='Shallow60':
                skip={z['i'] for z in sub if z['lo'] and zero(z['r']['B'])}
                times.append(sum(e['price'] for e in train.events('core',a,k) if e['event']=='answer' and e['i'] in skip)/1000)
    pts=[]
    for w,q in rd('entrants.json').items():
        if q['fit']==a and q['contrast']=='parent':
            for p in sorted((root18/'games').glob(w+'-*/b*/games.pgn')):
                for g in p.read_text().split('[Event ')[1:]:
                    h=dict(re.findall(r'^\[(\w+) "(.*?)"\]',g,re.M))
                    pts.append(.5 if h['Result']=='1/2-1/2' else int((h['White']=='Janus')==(h['Result']=='1-0')))
    assert len(pts)==400;vs.append(stats.mean(pts))
    print(a,len(out),flush=True)
 p=stats.mean(vs);e=2.13144954556*stats.stdev(vs)/4
 print(ct,len(out),stats.mean(times),p,p-e,p+e)
 save19('inherited.json',dict(deletion=out,count=ct,seconds=times,results=vs,interval=[p-e,p+e]))
def games():
 # payoffs in first mover's units. Order of lists breaks ties. Each action is a min of maxima.
 cases=dict(confluence=[[[0]],[[0]]],refutation=[[[0],[2,-3]],[[0]]],false=[[[0],[5]],[[0]]],tie=[[[0],[0]],[[0]]],later=[[[0,4]],[[0]]],third=[[[0]],[[0]],[[3]]])
 results={}
 for k,t in cases.items():
    v=[min(map(max,row)) for row in t]
    # threshold game, independent existential / universal solution
    assert v==[max(h for h in range(-10,11) if all(any(x>=h for x in r) for r in node)) for node in t]
    results[k]=v
 # A -> common zero or 3-2z, B always zero. H at z=0, tie variant -2z.
 for a in (0,3,10):
    values={z:min(0,a-2*z) for z in range(-4,5)}
    flip=min((abs(z) for z,y in values.items() if y<0),default=None)
    assert flip=={0:1,3:2,10:None}[a]
    results['switch'+str(a)]=[values,flip]
 # One feature with x=1,t=3 and penalty 2*n*w^2. Joining x=t=0 moves optimum from 1 to 1? 3/5=.6. use t=2.
 assert [min(range(-4,5),key=lambda w:(2-w)**2+2*n*w*w) for n in (1,2)]==[1,0]
 save19('trees.json',results)
if __name__=='__main__':games();historical()
