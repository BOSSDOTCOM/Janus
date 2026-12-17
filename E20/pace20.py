"""Estimate remaining time from the measured individual physical lanes, no study outcomes."""
import json,datetime as dt,sys
from pathlib import Path
from collections import defaultdict
R=Path(__file__).resolve().parent
def when(t):return dt.datetime.fromisoformat(t)
def pace():
 now=dt.datetime.now(dt.timezone.utc)
 lanes=defaultdict(list)
 for f in (R/'paid').glob('f??/*/done.json'):
    m=json.loads(f.read_bytes())
    j=m['segments'][-1]
    lanes[j['cpu']].append((when(j['finish']),m['seconds'],m['check']['n'],when(m['segments'][0]['utc'])))
 paid=sorted((R/'charges').glob('*.json'))
 job=sum(map(len,lanes.values()))
 assert sum(z[2] for v in lanes.values() for z in v)==5000*job
 print(now.isoformat(timespec='seconds'),job,'/ 5040,',job*5000,'questions,',len(paid),'/ 120 lane receipts')
 estimates=[]
 for k,v in sorted(lanes.items()):
    v.sort()
    work=sum(r[1] for r in v)
    remaining=1008-len(v)
    elapsed=(v[-1][0]-v[0][3]).total_seconds()
    recent=(v[-1][0]-v[-min(42,len(v))][3]).total_seconds()/min(42,len(v))
    eta=remaining*elapsed/len(v)/3600
    fast=remaining*recent/3600
    print('CPU %2d  %4d  %8.1f paid s  %5.3f ms/query  recent %5.3f  ETA %.2f / %.2f h, last %d s ago'%(
          k,len(v),work,work/(5*len(v)),recent/5,eta,fast,(now-v[-1][0]).total_seconds()))
    estimates.append([eta,fast])
 if estimates:print('Planned finish UTC at whole and recent pace',*[str((now+dt.timedelta(hours=max(t))).replace(microsecond=0)) for t in zip(*estimates)])
 print('Open',[f.parent.parent.name+'/'+f.parent.name for f in sorted((R/'paid').glob('f??/*/*.part'))])
if __name__=='__main__':pace()
