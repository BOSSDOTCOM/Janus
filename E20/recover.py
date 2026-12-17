"""One-time reconciliation of the initial no-exact-answer stops before normal looping."""
from collection import *
def recover():
 v=iter(paths('pilot0'))
 for i in range(5):
    path=chunk('pilot0')/f'{i:04}';f=path/'running.part';stat=f.stat()
    items=[position(u) for u in itertools.islice(v,BATCH)]
    h=hashlib.sha256(('\n'.join(items)+'\n').encode()).hexdigest()
    data=f.read_bytes();answers=list(unpack(data))
    for j,(a,_) in enumerate(answers):
        b=board(items[j].split()[2:])
        for u in a['pv']:b.push_uci(u)
    k=len(answers)
    job=dict(id=i,inputs=h,nodes=3072,size=len(items))
    # Unpurchased replacement prohibited. One missing call per worker after the last complete frame.
    t=dt.datetime.fromtimestamp(stat.st_mtime,dt.timezone.utc)
    old=R/'failures'/f'{i:04}.interrupted'
    f.rename(old)
    b=board(items[k].split()[2:])
    # 0000 is a typed missing token only for these 5 calls. Encode a1a1 (zero).
    raw=data+frame(dict(cp=32767,mate=None,d=0,n=0,pv=['a1a1']),0)
    put(path/'seg0.raw',raw)
    put(path/'segment0.json',dict(utc=dt.datetime.fromtimestamp(stat.st_ctime,dt.timezone.utc).isoformat(),finish=t.isoformat(),job=job,cpu=2+2*i,worker=None,begin=0,end=k+1,sha=sha(path/'seg0.raw'),seconds=stat.st_mtime-stat.st_ctime,unknown=items[k],recovered=True))
    print(i,k,stat.st_mtime-stat.st_ctime)
if __name__=='__main__':recover()
