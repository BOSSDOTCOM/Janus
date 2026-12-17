from core15 import *
from features import both
import ctypes
pin(2)
def topo():
 b=ctypes.create_string_buffer(16384);n=ctypes.c_ulong(len(b))
 assert ctypes.windll.kernel32.GetLogicalProcessorInformationEx(0,b,ctypes.byref(n))
 i=0;ms=[]
 while i<n.value:
    ms.append(hex(int.from_bytes(b[i+32:i+40],'little')))
    i+=int.from_bytes(b[i+4:i+8],'little')
 return ms
for j in (12,13,14):
 for line in (base/f'E{j}/manifest.sha256').read_text().splitlines():
    h,p=line.split(' ',1);assert sha(base/p)==h,p
for m in 'ACDKH':
 f=command(m);assert get('pins.json')[str(f.relative_to(base))]==sha(f)
print('integrity pass',topo(),flush=True)
qs={}
for m in 'ACDKHJ':
 with Client(command(m)) as c:
    activate(c,m)
    qs[m]=[sig(query(c,r['moves'],limit)) for r in sample('pilot')[:12] for limit in ['depth 4','nodes 30000']]
assert qs['J']==qs['C'] and qs['H']==qs['D']
assert len({str(q) for q in qs.values()})==4
for i in range(24):
 if len({str(qs[m][i]) for m in 'ACKH'})==4:break
print('witness',i,{m:v[i][1][-1][:2] for m,v in qs.items()})
put('identity.json',qs)
z=0
for p in (root14/'probe').glob('*.json'):
 q=json.load(open(p))
 a,b=both(board(q['path']),True)
 x=[m-n for m,n in zip(a,b)]
 assert x==q['x']['root']
 z+=1
print('root features',z)
for key in ['test38','main478','second150']:
 p=data('test.json')['records_selected'][38]['moves'] if key=='test38' else get('probe/'+key+'.json')['path']
 with Client(command('H')) as c:
    use(c,'H')
    print(key,[query(c,p,'depth '+str(d))['move'] for d in [3,4,5]])
gs=sum([gameset(root14/'games'/f'DC-{i}')[1] for i in range(4)],[])
x=[(a['score']+b['score'])/2 for a,b in zip(gs[::2],gs[1::2])]
print('E14 pairs',len(x),[x.count(j/4) for j in range(5)],st.mean(x),st.variance(x),[st.mean(x)+s*1.96*st.stdev(x)/20 for s in (-1,1)])
assert st.mean(x)==.499375
for name in ['solo','pilot']:
 t=sum([gameset(p)[1] for p in sorted((here/'games').glob(name+'-*'))],[])
 print(name,len(t),st.mean(a['score'] for a in t),st.variance((a['score']+b['score'])/2 for a,b in zip(t[::2],t[1::2])),set(a['reason'] for a in t))
