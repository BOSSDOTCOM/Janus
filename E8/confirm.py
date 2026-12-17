"""Frozen structural run. Completed matching files are resumable. Never time here."""
import sys,concurrent.futures as futures
from sample import sample
from develop import pool
from pathlib import Path
import hashlib
def verify():
    for s in Path('freeze.sha256').read_text().splitlines():
        h,f=s.split(' ',1)
        assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
def jobs(arm):
    sample(arm,arm+'4',4,256 if arm=='balanced' else 768,pool+[9,10,11])
    if arm=='balanced':return
    for name,d,n,m,e,p in [
        ('5',5,144,[0,1,2,5,7,15,64,100,101],0,0),
        ('pvs',4,192,[0,1,2,5,7,15,64],0,1),
        ('alt',4,192,[0,1,5,7,15,64],1,0),
        ('ray',4,96,[0,1,5,15,64],2,0),
        ('6',6,12,[0,1,15,64],0,0)]:
        sample(arm,arm+name,d,n,m,e,p)
if __name__=='__main__':
    if '--replay' not in sys.argv:verify()
    with futures.ThreadPoolExecutor(max_workers=3) as pool8:list(pool8.map(jobs,['test','replica','balanced']))
