from sample import *
from concurrent.futures import ThreadPoolExecutor
import json,hashlib
def verify():
 for line in Path('freeze.sha256').read_text().splitlines():
    h,f=line.split(' ',1)
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
def jobs(arm):
 obj=json.load(open('nominees.json'))
 programs=[obj['A'],obj['B']]+obj['challengers']
 main=list(dict.fromkeys([0,1,2,3,5,7,8,9,10,11,12,17,18,19,68,69,70,71,72,73,100,101]+programs))
 visible=list(dict.fromkeys([0,1,7,8,9,17]+programs))
 if arm=='stress':
    cell(arm,'stress4',4,64,main)
    return
 for d in [5,4]:
    cell(arm,arm+str(d),d,256,main)
 # Grid controls absent above use a separate file only.
 missing=[m for m in hand if m not in main]
 if missing:cell(arm,arm+'grid',5,32,missing)
 cell(arm,arm+'6',6,24,visible)
 for e,tag in [(1,'alt'),(2,'ray')]:cell(arm,arm+tag,5,64,visible,e)
 for q in (0,2):cell(arm,arm+'q'+str(q),4,64,visible,0,q)
if __name__=='__main__':
 verify()
 with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(jobs,['test','replica','stress']))
