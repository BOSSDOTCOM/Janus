"""Selected one-site controlled information transfers. Original native worker remains untouched."""
from pathlib import Path
import sys,csv,tempfile,subprocess as sp
from collections import defaultdict
from itertools import permutations
assert __debug__
here=Path(__file__).resolve().parent
wd=here.parents[1]/'E8'
dest=here/sys.argv[1]
gids=[r.split('|')[1] for r in (wd/'data/train.txt').read_text().splitlines()]
sites=defaultdict(dict)
for r in csv.DictReader((dest/'sites.csv').open()):
    if r['d'] in ['4','5'] and r['policy'] in ['cheap','strong']:
        sites[r['game'],r['d'],r['pvs']][r['policy']]=r
jobs=[]
for (g,d,p),v in sites.items():
    c=v['cheap']['first'];h=v['strong']['first']
    if c!=h:jobs.append(f'{gids.index(g)} {d} {p} {h} {c}\n')
if '--audit' not in sys.argv:
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp)/'transfer.cpp';exe=Path(tmp)/'transfer.exe'
        header=(here/'sites.cpp').read_text().split('int main(int argc',1)[0]
        source.write_text(header+(here/'handoff.cpp').read_text())
        sp.run(['clang++','-std=c++20','-O3','-march=native','-I',str(here),str(source),'-o',str(exe)],check=True)
        raw=sp.check_output([exe],input=''.join(jobs),text=True,cwd=wd,timeout=100)
        with (dest/'mix.csv').open('x') as f:f.write(raw)
legs=defaultdict(dict)
for row in csv.DictReader((dest/'mix.csv').open()):
    index=row['game'],row['d'],row['pvs']
    C=sites[index]['cheap'];H=sites[index]['strong']
    for k,v in [('strong',H['first']),('cheap',C['first']),('score',H['value']),('donorN',H['n']),('donorLocal',H['local']),('local',C['local'])]:assert row[k]==v
    mask=int(row['mask'])
    if mask==0:assert row['n']==C['n'] and row['retries']==C['retries']
    if mask==7:assert int(row['n'])-int(C['local'])==int(H['n'])-int(H['local']) and row['retries']==H['retries']
    assert mask not in legs[index]
    legs[index][mask]=int(row['n'])
assert len(legs)==len(jobs)
with (dest/'allocation.csv').open('w',newline='') as f:
    out=csv.writer(f)
    out.writerow('game d pvs local total later TT6 killers6 history6'.split())
    for d,p in [('4','1'),('5','1'),('4','0'),('5','0')]:
        records=[]
        for (g,dd,pp),m in legs.items():
            if (dd,pp)!=(d,p):continue
            assert len(m)==8
            shares={1:0,2:0,4:0}
            for order in permutations([1,2,4]):
                z=0
                for bit in order:
                    shares[bit]+=m[z|bit]-m[z];z|=bit
            total=int(sites[g,d,p]['strong']['n'])-m[0]
            local=int(sites[g,d,p]['strong']['local'])-int(sites[g,d,p]['cheap']['local'])
            assert sum(shares.values())==6*(total-local)
            vals=(local,total,total-local,*shares.values())
            out.writerow([g,d,p,*vals])
            records.append(vals)
        print('d',d,'pvs',p,'pairs',len(records))
        for name,group in zip(('local','total','later','TT','killer','history'),zip(*records)):
            den=6 if name in ('TT','killer','history') else 1
            print(name,'sum',sum(group)/den,'abs',sum(map(abs,group))/den,'range if omit one', (sum(group)-max(group))/den,(sum(group)-min(group))/den)
