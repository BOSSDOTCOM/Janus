"""Before network integration. Regenerate the frozen arithmetic on v01."""
from util20 import *
import build15 as old
def check(offline=False):
 pins=obj('../E19/preflight.json')['pins'] if offline else pinned()
 assert sha(H)==pins[str(H.relative_to(root))]
 assert (R/'Mandate.sha256').read_text().strip()==sha(R/'Mandate.md')
 h=O/'onlyH'
 old.emit(h,old.prior)
 records={}
 for key in ('native','portable'):
    records[key]=build(h/'uci.cpp',h/(key+'.exe'),portable=key=='portable')
 inputs=[z['moves'] for z in obj('../E19/books/dev.json')['records_selected'][:24]]
 v=[]
 with ExitStack() as s:
    anchorH=anchor(s)
    players=[anchorH]+[s.enter_context(Client(h/(k+'.exe'))) for k in records]
    for c in players:c.set(Diagnostics='true')
    for i,path in enumerate([[]]+inputs):
        for limit in ['depth 3','nodes 15000']+(['depth 5'] if i%6==0 else []):
            obs=[ask(c,path,limit) for c in players]
            def full(z):return sig(z)+[z[k] for k in 'total completed evals qnodes probes hits writes replay retries'.split()]
            assert all(full(q)==full(obs[0]) for q in obs)
            v.append([path,limit,full(obs[0])])
 put('anchor.json',dict(source=sha(root/'engine/v01/play.h'),pins=pins,option=15,builds=records,queries=v))
 print('PASS H',len(v),'traces, two builds vs E14 Model 15')
if __name__=='__main__':check('offline' in sys.argv)
