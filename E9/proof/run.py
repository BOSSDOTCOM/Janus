"""Isolated deterministic search replay. python -B run.py fresh_directory"""
import csv,hashlib,json,subprocess as sp,sys,tempfile,time
from pathlib import Path
assert __debug__
home=Path(__file__).resolve().parent
root=home.parents[1]
wd=root/'E8'
dest=home/sys.argv[1]
assert sys.argv[1].isidentifier()
dest.mkdir(exist_ok=True)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run():
    sources=['E8/data/train.txt','E8/secondrun.h','E8/second.h','E8/secondgames.h','E8/admission.h','E8/rules.h','E9/proof/sites.cpp','E9/proof/run.py','E9/proof/Protocol.md','E9/proof/Prior.md']
    src={name:digest(root/name) for name in sources}
    assert src['E8/second.h']=='c113d7ce1a72d279ebba0592518ecab1f3e9a053656ae277d0c13e747928c2a7'
    assert src['E8/data/train.txt']=='80f4a62f2b7c1b551009dd0500d5cdacb3f54b9b4be0444b0a54d571f13a684e'
    for line in (wd/'archive.sha256').read_text().splitlines():
        h,name=line.split(' ',1)
        if name.startswith('../engine/') or 'E8/'+name in sources:assert h==digest(wd/name)
    manifest=dest/'sources.json'
    if manifest.exists():
        old=json.loads(manifest.read_text())
        # The first parser stopped at the site record field count after
        # collecting all ten segments. No second search is used for repair.
        if old['E9/proof/run.py']=='b2d38877ab4a960ee0e916e0c3fa1d5430685fd691b3fe8b28a1d5832e0f87a9':
            old['E9/proof/run.py']=src['E9/proof/run.py']
        assert old==src
    else:manifest.write_text(json.dumps(src,indent=2)+'\n')
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        exe=td/'site.exe'
        sp.run(['clang++','-std=c++20','-O3','-march=native','-Wall','-Wextra',home/'sites.cpp','-o',exe],check=True)
        with (dest/'times.log').open('a') as log:
            for d,p in [(4,1),(5,1),(6,1),(4,0),(5,0)]:
                stem=f'd{d}p{p}'
                elapsed=0
                for seg,lo,hi in [('pilot',0,4),('rest',4,{4:128,5:80,6:8}[d])]:
                    output=dest/(stem+seg+'.rows')
                    if output.exists():
                        _,dur,h=next(r.split() for r in (dest/'times.log').read_text().splitlines() if r.startswith(output.name+' '))
                        assert digest(output)==h
                        elapsed+=float(dur)
                    else:
                        scratch=dest/(output.name+'.part')
                        if scratch.exists():raise RuntimeError(str(scratch)+' interrupted')
                        then=time.perf_counter()
                        sp.run([exe,str(d),str(p),str(lo),str(hi),scratch],cwd=wd,check=True,timeout=150-elapsed)
                        cost=time.perf_counter()-then
                        elapsed+=cost
                        print(output.name,cost,digest(scratch),flush=True,file=log)
                        print(output.name,round(cost,3),flush=True)
                        scratch.rename(output)
                    if d==6 and seg=='pilot' and elapsed>45:break
    with (dest/'candidates.csv').open('w',newline='') as cf,(dest/'sites.csv').open('w',newline='') as sf:
        cw,sw=csv.writer(cf),csv.writer(sf)
        sw.writerow('game d pvs policy value move n ev retries child prefix alpha beta legal hint first firstN cut count local calls tt killers history tests'.split())
        cw.writerow('game d pvs rank key priority piece victim promo check degree history exact fullVisits nullScore nullVisits wideScore wideVisits proofVisits'.split())
        for f in sorted(dest.glob('*.rows')):
            for r in csv.reader(f.open()):
                if r[0]=='S':
                    assert len(r)==27,len(r)
                    sw.writerow(r[1:-1])
                else:
                    assert len(r)==20,len(r)
                    cw.writerow(r[1:])
if __name__=='__main__':run()
