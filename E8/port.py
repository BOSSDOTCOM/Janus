"""Decision-equivalence check against the separately implemented E8 mode 15."""
from pathlib import Path
import csv,subprocess as sp,sys
assert __debug__
moves={}
for p in Path('data').glob('*.txt'):
    if p.stem not in ['train','dev','test','replica','balanced']:continue
    for line in p.read_text().splitlines():
        group,g,fen,path=line.split('|');moves[g]=path
inputs=[];outputs=[]
for raw in ['dev','balanced4','learn4','learn5']+[arm+tag for arm in ('test','replica') for tag in ('4','5','6','alt')]:
    for row in csv.DictReader(open('raw/'+raw+'.csv')):
        if row['method']!='15':continue
        inputs.append(' '.join([row['game'],row['d'],row['eval'],moves[row['game']]]))
        outputs.append(' '.join(row[k] for k in ['game','value','n','pv']))
for native in [False,True]:
    sp.run([sys.executable,'-B','../engine/guarded.py']+(['--native'] if native else []),check=True)
    exe='../out/guarded/check.exe'
    sp.run(['clang++','-std=c++20','-O3','-I../engine','-march=native' if native else '-DCORE_PORTABLE','port.cpp','-o',exe],check=True)
    result=sp.check_output([exe],text=True,input='\n'.join(inputs)+'\n',timeout=120).splitlines()
    assert len(result)==len(outputs)
    for i,(a,b) in enumerate(zip(result,outputs)):assert a==b,(i,a,b)
    print('native' if native else 'portable',len(result),'values visits lines agree',flush=True)
    print(sp.check_output(['../out/guarded/janus-full.exe','4','r3k2r/pppqbppp/2npbn2/1B2p1B1/4P3/P2P3P/1PP2PP1/RN1QK1NR w KQkq - 5 8'],text=True).strip())
