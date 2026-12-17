import json,csv
from pathlib import Path
from collections import defaultdict
folder=Path('analysis')
def read(f):return list(csv.DictReader(open(folder/(f+'.csv'))))
D={k:read(k) for k in ['times','timing','work']}
D['names']={k:v for k,v in enumerate(['Hints','Full','Replay','Bounds first','Prefix','Clock tag','Planes','Differences','Incremental','Generated','Disjoint','Packed','Wide planes','Tag alone','Work dose','Reuse','Clear','Generation','Reuse planes','Reuse packed','Clock only','EP only'])}
D['names'].update({90:'E9',91:'E10',92:'Screen',93:'E10 planes'})
dif={(x['sample'],x['game']):int(x['delta']) for x in read('individual') if x['m']=='15'}
for r in D['times']:
 s=r['sample'];r['vn']=0 if 'proof' in s or 'direct' in s else dif[('test' if s.startswith('test') else 'replica')+'6',r['game']]
grid=defaultdict(list)
for r in read('grid'):
 if r['sample'].endswith('cap') and int(r['m']) not in (14,16,17):grid[r['sample'][:-3],int(r['m']),int(r['slots']),int(r['charge']),int(r['visits'])].append(float(r['ms']))
assert all(len(x)==2 for x in grid.values())
D['grid']=[dict(arm=a,m=m,n=n,b=b,v=v,ms=sum(t)/2) for (a,m,n,b,v),t in grid.items()]
c=list(csv.DictReader(open('census.csv')))
D['depth']=[]
for d in range(4,8):
 rs=[r for r in c if int(r['D'])==d and r['m']=='24' and r['plan']=='0']
 def total(k,w='01'):return sum(int(r[k]) for r in rs if r['w'] in w)
 D['depth'].append(dict(d=d,cross=total('cross','0')-total('dead','0'),r=total('fail','0')+total('cross','0'),w=total('fail','1')+total('cross','1'),moves=total('moves'),shared=total('shared'),fail=total('fail'),j=[total('j'+str(i),'0') for i in range(7)],a=[total('a'+str(i),'1') for i in range(10)]))
page=Path('explorer.html').read_text('utf8').replace('__DATA__',json.dumps(D,separators=(',',':')))
(folder/'explore.html').write_bytes(page.encode())
