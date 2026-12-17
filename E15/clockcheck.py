from core15 import *
import re
from collections import Counter
def clock(n):
 a,b=read('config/'+n+'-0.json')['limits'][0][3:].split('+')
 inc=round(1000*float(b));initial=round(1000*float(a))+inc
 stamps=0;sides=Counter();res=[];out=[]
 for f in sorted((here/'games').glob(n+'-*/b*/games.pgn')):
    for i,g in enumerate(f.read_text().split('[Event ')[1:]):
        fields=dict(re.findall(r'^\[(\w+) "(.*?)"\]',g,re.M))
        remain=[initial]*2
        for j,tag in enumerate(re.findall(r'\{([^}]*)\}',g)):
            if tag=='book':continue
            m=re.search(r'([\d.]+)s, tl=(-?[\d.]+)s',tag)
            assert m,tag
            elapsed,left=map(lambda v:round(float(v)*1000),m.groups())
            stamps+=1
            k=j%2
            mismatch=left-remain[k]+elapsed-inc
            remain[k]=left
            if abs(mismatch)>2:
                out.append([str(f.relative_to(here).as_posix()),i,j,mismatch])
                sides[fields['Black' if k else 'White']]+=1
            res.append(mismatch)
 assert stamps==read('results/'+n+'.json')['tags']
 return dict(n=stamps,over2=sides,total=sum(res),peak=max(map(abs,res)),out=out)
if __name__=='__main__':
 o={k:clock(k) for k in 'HC cross slow common Hsf Csf BTFT BTH FTH'.split()}
 put('check/timers.json',o)
 for k,v in o.items():print(k,v['n'],v['over2'],v['total'],v['peak'])
