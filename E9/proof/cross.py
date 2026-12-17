"""Independent reconciliation against frozen E8 and conservation tests on E9 structural logs."""
import csv,sys
from pathlib import Path
from collections import defaultdict
assert __debug__
home=Path(__file__).resolve().parents[1]
def load(f):return list(csv.DictReader(f.open()))
def check(r):
    v=lambda k:int(r.get(k,0))
    assert v('normal')+v('probe')+v('rework')==v('n')
    assert v('narrow')+v('middle')+v('wide')==v('n')
    assert v('n')==v('edges')+v('retry')+max(1,v('d')-1)
    assert v('scouts')==sum(v(k) for k in ('reject','direct','inside','saved','retry','deferred'))-v('returned')
    assert v('deferred')>=v('returned')
    assert v('known')>=v('saved') and v('scouts')>=v('known')
    assert v('used')<=v('compatible')<=v('reads')
    assert v('outerProbe')+v('outerRetry')<=v('n')
for name in ('test','replica'):
    data=load(home/'raw'/('old'+name+'.csv'))
    for r in data:check(r)
    print('D4 accounting PASS',name,len(data))
    for scout in (False,True):
        old=load(home.parent/'E8'/'raw'/(name+('pvs' if scout else '4')+'.csv'))
        for mode,m in [(0,15),(100,0)]:
            here=[r for r in data if int(r['method'])==mode+scout]
            ref=[r for r in old if int(r['method'])==m][:192]
            assert len(here)==len(ref)==192
            for cur,prev in zip(here,ref):
                for k in ('game','d','value','key','n','q','ev','gen','edges','cuts','first','hits','prefix','scouts','pv'):
                    assert cur[k]==prev[k],(k,cur['game'])
                assert cur['retry']==prev['again']
            print('full replay',mode+scout,*[sum(int(r[k]) for r in here) for k in ('n','normal','probe','rework','scouts','retry')], 'inclusive E8 retry',sum(int(r['redo']) for r in ref))
    for a,b in [(0,1),(100,101),(102,103),(104,105)]:
        left,right=(sum(int(r['n']) for r in data if int(r['method'])==m) for m in (a,b))
        print('PVS change',a,b,round(100*(right/left-1),4))
for fname in sys.argv[1:]:
    records=load(Path(fname))
    for row in records:check(row)
    print(fname,len(records),'accounting PASS')
