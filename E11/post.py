"""After the registered study, isolate phases and check all archive derivatives."""
from pathlib import Path
import subprocess as sp,sys,csv,statistics as st
from collections import defaultdict
out=Path('../out/e11')
exe=out/'phases.exe'
if '--collect' in sys.argv:
 sp.run(['clang++','-std=c++20','-O3','-march=native','-DFAST10','-I.','-I'+str(out),'phases.cpp','-o',exe],check=True)
 with open('phases.csv','xb') as z:sp.run([exe],stdout=z,check=True)
def data(p):return list(csv.DictReader(open(p)))
def lookup(a):
 return {(r['game'],r['m'],r['slots']):(r['value'],r['n'],r['key']) for r in data('raw/'+a+'cap.csv')}
stats=defaultdict(list)
ledger={a:lookup(a) for a in ['test','replica']}
for r in data('phases.csv'):
 assert ledger[r['arm']][r['game'],r['m'],'1024'][:2]==(r['value'],r['n'])
 if int(r['pass']):stats[r['m']].append(r)
for k,z in stats.items():
 print(k,len(z),*[round(st.median(int(t[x]) for t in z)/1000,2) for x in ['setup','execute','destroy']])
for f in sorted(Path('port').glob('*.csv')):
 s=defaultdict(int)
 for r in data(f):
  assert ledger[r['arm']][r['game'],'15' if r['m']=='94' else '91',r['slots']]==(r['value'],r['n'],r['key'])
  if r['kind']=='grid':s[r['m']+':'+r['slots']]+=int(r['ns'])
 print(f.name,[(k,round(v/2e6,3)) for k,v in sorted(s.items())])
