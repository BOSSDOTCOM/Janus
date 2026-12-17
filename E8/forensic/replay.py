"""From E8 run python -B forensic/replay.py. Uses only training roots."""
from pathlib import Path
import csv,os,time,sys,tempfile,subprocess
assert __debug__
os.chdir(Path(__file__).resolve().parent.parent)
def rows(name):
    with open(name) as f:return list(csv.DictReader(f))
data={}
for x in rows('raw/train4.csv'):
    assert x['d']=='4' and x['eval']==x['pvs']=='0'
    data.setdefault(x['game'],{})[int(x['method'])]=int(x['n']),int(x['value'])
assert len(data)==1024
games=['16bf6df995b14fc2 2 231 658970 89122','16bf6df995b14fc2 0 231 658970 11832']
for m in [0,2]:
    for g in sorted(data,key=lambda g:(data[g][m][0]-data[g][1][0],g))[:3]:
        n,v=data[g][1];k,expected=data[g][m]
        assert v==expected and n>k
        games.append(f'{g} {m} {v} {n} {k}')
path=Path('forensic')
(path/'games.txt').write_text('\n'.join(games)+'\n')
with tempfile.TemporaryDirectory() as td:
    exe=str(Path(td)/'probe.exe')
    subprocess.run(['clang++','-std=c++20','-O3','-march=native','forensic/probe.cpp','-o',exe],check=True,timeout=20)
    subprocess.run([exe],input=(path/'games.txt').read_bytes(),check=True,timeout=65)

