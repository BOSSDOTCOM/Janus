"""For a known interrupted diagnostic between complete observations ONLY. Retain byte-identical records."""
from blocks20 import *
def salvage(group,b,pid,reason,digest):
 f=target(group,b)
 assert not any((f/name).exists() for name in ['receipt.json','data.z'])
 old=sorted(f.glob('segment-*.json'))
 j=sum(obj(x)['end']-obj(x)['begin'] for x in old)
 partial=f/'inflight.part'
 raw=partial.read_bytes()
 assert sha(partial)==digest and raw.endswith(b'\n')
 records=[json.loads(q) for q in raw.splitlines()]
 assert len(records) and all(v['index']==j+k for k,v in enumerate(records))
 before=partial.stat()
 m=dict(begin=j,end=j+len(records),
   start=dt.datetime.fromtimestamp(before.st_ctime,dt.timezone.utc).isoformat(),
   stop=dt.datetime.fromtimestamp(before.st_mtime,dt.timezone.utc).isoformat(),
   seconds=max(before.st_mtime-before.st_ctime,sum(v['elapsed'] for v in records)),
   sha=digest,pid=pid,reason=reason,estimator='max(file write minus creation, observed calls)')
 dest=f/f'segment-{len(old):03d}.raw'
 assert not dest.exists()
 partial.rename(dest)
 put(dest.with_suffix('.json'),m)
 print('Retained',m)
if __name__=='__main__':
 group,b,pid,reason,digest=sys.argv[1:]
 salvage(group,b,int(pid),reason,digest)
