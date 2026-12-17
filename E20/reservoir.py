"""Unscored source allocation. Pilot and confirmation separated. Scratch only until reservations frozen."""
from util20 import *
D=O/'pool'
P=O/'picks'
def main():
 ref=obj('../E19/selection.json')['sources']
 rows=[json.loads((D/(m+'.json')).read_bytes()) for m in ref]
 assert all(r['raw']==sha(D/r['month']) and r['source']==ref[r['month']]['sha256'] for r in rows)
 put('data/months.json',rows)
 put(O/'months.txt',''.join(m+'\n' for m in ref).encode())
 exe=O/'pick.exe'
 build('E20/pick.cpp',exe)
 if not (P/'receipt').exists():
    t=clock()
    P.mkdir(exist_ok=True)
    cmd=[exe, O/'months.txt','320000','1050000',P, '500']
    with (P/'counts.txt').open('wb') as g:sp.run(cmd,check=True,stdout=g)
    put(P/'receipt',dict(seconds=clock()-t,build=sha(exe),outputs={f.name:sha(f) for f in sorted(P.glob('*.txt'))}))
 r=json.loads((P/'receipt').read_bytes())
 for k,v in r['outputs'].items():assert sha(P/k)==v
 put('data/reservoir.json',r)
 put('data/counts.txt',(P/'counts.txt').read_bytes())
 print('verified raw',sum(t['read'] for t in rows),'games',sum(t['n'] for t in rows),r['seconds'])
if __name__=='__main__':main()
