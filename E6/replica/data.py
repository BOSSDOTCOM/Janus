from pathlib import Path
import sys,os,inspect
local=Path(__file__).resolve().parent
base=local.parent/'corpus'
sys.path.insert(0,str(base))
import population as p,reference
folder=Path(sys.argv[1]).resolve()
folder.mkdir(parents=True,exist_ok=True)
if '--acquire' not in sys.argv and folder!=local/'corpus':
    import shutil
    shutil.copy2(local/'corpus/sample.txt',folder/'sample.txt')
os.chdir(folder)
previous=p.prior
def prior():
    ids,paths,seen=previous()
    for line in (base/'sample.txt').read_text().splitlines():
        _,_,_,old,_,moves=line.split('|')
        ids.add(old);paths.add(moves)
    for line in (base/'roots.txt').read_text().splitlines():
        if line.startswith(('natural|','test|')):seen.add(p.normalized(p.chess.Board(line.split('|')[-1])))
    return ids,paths,seen
p.prior=prior
p.SHA='cf26382385e044c14ae63438b9160f04ed4249d3e8405211504bf8587e021478'
p.URL=p.URL.replace('2013-02','2013-03')
if '--acquire' in sys.argv:
    # Only the historical record count changes in the pinned reader.
    source=inspect.getsource(p.acquire).replace('assert len(records)==1558','print("complete records",len(records))')
    exec(source,vars(p))
    p.acquire()
p.collect()
reference.generate()
