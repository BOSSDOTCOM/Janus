import csv,hashlib
from pathlib import Path
from collections import Counter
assert __debug__
for f in ['archive','freeze','supplement']:
 lines=Path('../E9/'+f+'.sha256').read_text().splitlines()
 for line in lines:
  h,p=line.split(' ',1)
  assert hashlib.sha256((Path('../E9')/p).read_bytes()).hexdigest()==h
 print('E9',f,len(lines))
for d in [4,5]:
 t=Counter()
 for arm in ['test','replica']:
  seen={}
  for r in csv.DictReader(open('../E9/raw/'+arm+str(d)+'.csv')):
   m=int(r['method'])
   if m in [0,1,8,11,69,54]:
    assert seen.setdefault(r['game'],r['value'])==r['value']
    t[m]+=int(r['n'])
  assert len(seen)==256
 print(d,sorted(t.items()),'savings',t[1]-t[8],'fractions',[(m,(t[1]-t[m])/(t[1]-t[8])) for m in (69,11)])
for r in csv.DictReader(open('../E9/analysis/timing.csv')):
 a=100*(1-float(r['msB'])/float(r['msA']))
 assert abs(a-float(r['save']))<1e-6
 print(r['name'],round(a,4))
