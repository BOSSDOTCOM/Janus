"""Build only after player lock. Ties are H predictions, not chess truth."""
from collection import *
import blocks20 as blocks
import functools
families20={'converge':48,'placement':8,'distinct':24,'equal':32,'ordinary':24}
ORD=['test','rep']
@functools.lru_cache(None)
def roots(a):
 if a=='exposed':
    return [sample(obj('../E19/case'+k+'.json')['screen'],k) for k in ['75','1119']]
 if a=='panel':return obj('measurement/panel.json')['rows']
 out=[]
 for j,z in enumerate(records(a)):
    i,=z['indices']
    out.append(dict(i=j,game=z['game'],path=z['moves'][:i],month=z['month'],winner=z['result'],ply=i))
 return out
def sample(r,key):
 return dict(i=key,game=r['game'],path=r['path'],moves=r['moves'],old=r['old'],gap=r['gap'],B=r['B'])
def locate(r):
 if r['reason']!='ok':return r['reason']
 a,b=[board(r['path']+v['it']['pv']) for v in r['old']]
 if not any(r['B'][1:17]):
    if a.board_fen()!=b.board_fen():return 'distinct'
    return 'converge' if a.epd()==b.epd() else 'placement'
 if a.board_fen()!=b.board_fen() and r['gap']==0:return 'equal'
 return 'ordinary'
def check(i,z):
 r=z['screen'];c=roots('switch')[i]
 assert c['path']==r['path'] and r['game']==c['game']
 assert z['i']==i and z['kind']==locate(r)
 if r['reason']=='ok':
    assert r['old'][0]['it']['score']-r['old'][1]['it']['score']==r['gap']
    for m,u in zip(r['moves'],r['old']):
        h=u['it']['pv']
        assert h[0]==m;board(r['path']+h)
def lane(j):
 pin(2+2*j)
 sys.path.insert(0,str(root/'E19'))
 import buy19 as old
 with ExitStack() as s:
    c=old.client19(s,'H')
    def act(i):
        u=roots('switch')[i]
        r=old.collect.screen(c,dict(moves=u['path'],game=u['game']))
        k=locate(r)
        if r['reason']=='ok':
            assert (k in ['converge','distinct','placement'])==old.zero(r['B'])
            if old.zero(r['B']):assert old.state(r)==('state' if k=='converge' else k)
        return dict(i=i,screen=r,kind=k)
    for p in range(j,55,5):
        blocks.execute('screen',f'{p:02}',list(range(100*p,100*p+100)),act,check)
        print('screen',j,p,utc(),flush=True)
def select():
 current=Counter();counts=Counter()
 chosen=[];n=0
 for i,z in enumerate(blocks.read('screen')):
    check(i,z)
    n+=1;k=z['kind'];counts[k]+=1
    if k in families20 and current[k]<families20[k]:
        row=roots('switch')[i].copy()
        row.update(sample(z['screen'],i),kind=k)
        chosen.append(row);current[k]+=1
 assert n==5500 and len({v['game'] for v in chosen})==len(chosen) and len(chosen)>0
 put('measurement/panel.json',dict(total=counts,selected=current,rows=chosen))
 print('screen complete',n,'sample',len(chosen),flush=True)
def trial():
 pin(0)
 sys.path.insert(0,str(root/'E19'))
 import buy19 as old
 counts=Counter();ev=[]
 with ExitStack() as s:
    c=old.client19(s,'H')
    for z in [*roots('exposed'),*roots('choice')[:32]]:
        r=old.collect.screen(c,dict(moves=z['path'],game=z['game']))
        k=locate(r);counts[k]+=1
        if 'old' in z:
            assert k==locate(dict(z,reason='ok'))
            assert z['moves']==r['moves'] and z['B']==r['B']
        if r['reason']=='ok':
            assert (k in ['converge','distinct','placement'])==old.zero(r['B'])
            if old.zero(r['B']):assert old.state(r)==('state' if k=='converge' else k)
        ev.append([k,z['game'],r.get('moves'),r.get('B')])
 print('PASS',counts)
 put('verification/screen-dev.json',ev)
def authorized():
 f=R/'lock-players.json'
 assert f.exists()
 return sha(f)
def screen():
 authorized();pinned()
 with cf.ProcessPoolExecutor(5) as pool:list(pool.map(lane,range(5)))
 select()
if __name__=='__main__':globals()[sys.argv[1]]()
