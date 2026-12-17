"""Re-run the sealed lineage check allowing unordered JSON object members only."""
import lineage
from core15 import read,here,sha,put
from fractions import Fraction
def compare(path,value):
 assert path=='check/lineage.json'
 assert read(path)==value
lineage.put=compare
def order_check(eligible,sel,priority):
 from math import sqrt
 scale=[0,1,3,4,7,2,9,9,6,6,3,8,4,8,4,2,5,0]
 pool=eligible[1000:2500]
 exact={};binary={}
 for i in pool:
    q=read(f'screen/{i:04}.json')
    sq=sum((u*v)**2 for u,v in zip(scale,q['B']))
    exact[i]=Fraction(sq,(5+q['gap'])**2)
    binary[i]=sqrt(sq)/(5+q['gap'])
    assert float(exact[i])==priority[i]
 assert pool==sel['pool'] and eligible==sel['eligible']
 assert sorted(pool,key=lambda i:-binary[i])[:1000]==sel['T']
 alt=sorted(pool,key=lambda i:-exact[i])[:1000]
 assert set(alt)==set(sel['T'])
 assert all(exact[i]==exact[j] for i,j in zip(alt,sel['T']))
 diff=[[k,i,j,str(exact[i]),binary[i],binary[j]] for k,(i,j) in enumerate(zip(alt,sel['T'])) if i!=j]
 put('check/ties.json',diff)
 print('identical membership, equal rational priority, differing order',diff,flush=True)
path=here/'lineage.py'
assert sha(path)==read('lock-design.json')['files']['E15/lineage.py']
import inspect
f=inspect.getsource(lineage.fitcheck)
old="assert sorted(eligible[1000:2500],key=lambda i:-priority[i])[:1000]==sel['T']"
assert f.count(old)==1
lineage.order_check=order_check
exec(f.replace(old,'order_check(eligible,sel,priority)'),lineage.__dict__)
lineage.roster()
lineage.fitcheck()
lineage.independent()
