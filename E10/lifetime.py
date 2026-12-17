"""Frozen trajectory of the original 1,024-way-address (one record each) worker."""
from trial import *
import gzip,heapq
base=Path(sys.argv[1] if len(sys.argv)>1 else 'life')
base.mkdir(exist_ok=True)
out.mkdir(exist_ok=True,parents=True)
def emit():
 s=Path('store.h').read_text().replace('#include "codec.h"','#include "codec.h"\n#include <map>\n#include <iostream>')
 s=s.replace('struct Counts{','''static std::map<std::array<U,5>,int> keys;
 inline int identity(const Board& b,const H* tr,int p,int d,int q){
    auto x=planes(b,tr,p,d,q);
    std::array<U,5> k{x.bits[0],x.bits[1],x.bits[2],x.bits[3],x.meta};
    return keys.try_emplace(k,int(keys.size())).first->second;
 }
 struct Counts{''')
 s=s.replace('METER(c.reads++;)','''std::cout<<"Q "<<identity(b,tr,p,d,q)<<' '<<idx(h)<<' '<<d<<' '<<a<<' '<<beta<<' '<<now<<"\\n";
        METER(c.reads++;)''')
 s=s.replace('int start=width*idx(h),where=start;', '''std::cout<<"W "<<identity(b,tr,p,d,q)<<' '<<idx(h)<<' '<<d<<' '<<lo<<' '<<hi<<' '<<end<<' '<<end-begin<<"\\n";
        int start=width*idx(h),where=start;''')
 for name,code in [('tracestore.h',s),('engine10.h',Path('memory.h').read_text().replace('store.h','tracestore.h')),('input.h',Path('games.h').read_text().replace('memory.h','engine10.h'))]:
    (out/name).write_text(code)
 exe=out/'trace.exe'
 sp.run(['clang++','-std=c++20','-O2','-march=native','-Wl,--stack,8388608','-I.','-I'+str(out),'trace.cpp','-o',exe],check=True)
 (base/'live.gz').write_bytes(gzip.compress(sp.check_output([exe]),mtime=0))
def paging(keys,k,ideal):
 # compulsory admission on misses. Classic unit-price, fixed sequence only.
 later={};times=[0]*len(keys)
 for i in range(len(keys)-1,-1,-1):
    times[i]=later.get(keys[i],len(keys));later[keys[i]]=i
 inmem={};heap=[];faults=0
 for i,x in enumerate(keys):
    if x not in inmem:
        faults+=1
        if len(inmem)==k:
            while True:
                stamp,y=heapq.heappop(heap)
                if inmem.get(y)==stamp:del inmem[y];break
    tag=-times[i] if ideal else i
    inmem[x]=tag;heapq.heappush(heap,(tag,x))
 return faults
def record():
 groups=defaultdict(Counter); stats=[];led=[]
 expected={r['game']:int(r['n']) for r in rows('../E9/raw/test5.csv') if r['method']=='8'}
 for line in gzip.open(base/'live.gz','rt'):
    kind,*s=line.split()
    if kind=='G':
        id=s[0];direct={};unlimited={};keys=[];new=[];hits=missing=old=0
    elif kind=='F':
        n,u,count,older=map(int,s)
        assert (expected[id],hits,len(new),old)==(n,u,count,older)
        stats.append([id,n,len(keys),hits,old,missing,len(new),paging(keys,1024,False),paging(keys,1024,True)])
        for rec in new:
            k,d,t,price,lo,hi,times,age,end,reason=rec
            z=groups[d,'lower' if hi==32000 else 'upper' if lo==-32000 else 'exact']
            z.update(stores=1,used=int(times>0),hits=times,price=price)
            if times:z['age']+=age
            led.append([id,*rec])
    else:
        k,i,d,a,b,t,*cost=map(int,s)
        if kind=='Q':
            keys.append(k)
            def answers(z):return z[0]<=a or z[1]>=b
            if i in direct and direct[i][0]==k and answers(direct[i][1]):
                hits+=1
                rec=direct[i][2]
                old+=int(rec[4]<b and rec[5]>a)
                if not rec[6]:rec[7]=t-rec[2]
                rec[6]+=1
            elif k in unlimited and answers(unlimited[k]):missing+=1
        else:
            now=[b,a]
            if i in direct:
                prior,limits,prev=direct[i]
                prev[8:]=[t,'join' if k==prior else 'evict']
                if k==prior:now=[min(limits[0],b),max(limits[1],a)]
            rec=[k,d,t,cost[0],a,b,0,0,0,'exit']
            new.append(rec);direct[i]=(k,now,rec)
            l,h=unlimited.get(k,[32000,-32000])
            unlimited[k]=[min(l,b),max(h,a)]
            assert unlimited[k][0]>=unlimited[k][1]
 with (base/'trace.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow('game n calls cut older extraUnbounded stores lruFaults minFaults'.split());w.writerows(stats)
 import io
 buf=io.StringIO()
 w=csv.writer(buf);w.writerow('game context d write price lower upper cut firstAge end reason'.split());w.writerows(led)
 (base/'writes.csv.gz').write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))
 with (base/'labels.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow('d kind stores used hits totalSubtreePrice sumFirstAge'.split())
    for k,z in sorted(groups.items()):w.writerow([*k,*[z[l] for l in ['stores','used','hits','price','age']]])
 print('fixed trace',*[sum(r[i] for r in stats) for i in range(1,9)])
emit()
record()
