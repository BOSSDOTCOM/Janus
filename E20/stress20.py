"""Power robustness under discrete reversed pair scores and a common time shock."""
from stats20 import *
def run():
 w=obj('qualification/winners.json')
 k=w['Neural']
 p=[x[-1] for x in obj('qualification/points.json') if x[1]==k]
 v=[x+y-1 for x,y in zip(p[::2],p[1::2])]
 a=[sum(abs(x)==j/2 for x in v) for j in [0,1,2]]
 assert sum(a)==100
 # Symmetrize these 100 pairs, preserving mass at a half point. Sample via C++.
 exe=O/'press.exe';build('E20/stress20.cpp',exe)
 z=sp.check_output([exe,*map(str,a),str(quantile(.9875,23))])
 x=json.loads(z);assert .963<x['independent']<.987 and x['common']<x['independent']
 put('checks/shocks.json',dict(model=k,bins=a,coverage=x))
 print(k,a,x)
if __name__=='__main__':run()
