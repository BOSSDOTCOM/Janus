"""Independent probes on held-out positions, fresh worker and no numerical memory."""
from measure import *
def check():
 pin(4)
 count=0; edges=0; pvs=0
 for a in ['m1','m2','l1','l2']:
    src=sample(a)
    for m in (['H','K','C'] if a[0]=='m' else ['H','BT','FT','BR','FR','Flip']):
        with Client(command(m)) as c:
            activate(c,m)
            for j in range(7,len(src),20):
                z=read(f'scan/{a}/{j:03}.json')
                p=src[j]['moves']
                c.send('ucinewgame')
                c.set(Entries=4092,Diagnostics='true')
                before=query(c,p,'nodes 30000')
                orig=z['q'][m]['n']
                assert sig(orig)==sig(before)
                for k in ('total','completed','hits','evals'):assert before[k]==orig[k]
                c.set(Entries=0,Diagnostics='false')
                now=query(c,p,'depth 4');old=z['q'][m]['4']
                for x,y in zip(now['iters'],old['iters']):
                    assert (x['score'],x['kind'])==(y['score'],y['kind'])
                edges+=now['move']!=old['move']
                pvs+=last(now)['pv']!=last(old)['pv']
                count+=1
 print(count,'reproduced 30k, D4 without numerical memory, changed moves/lines',edges,pvs)
if __name__=='__main__':check()
