"""Derive pilot inputs from complete source blocks. Keep non-timing replay code common."""
from examples import *
def derive(a,offline=False):
 t=clock()
 verify(a)
 obs,sec=prepare(a)
 tests=inspect_rows(a)
 put('checks/'+a+'.json',tests)
 if not offline:put('checks/'+a+'-cost.json',dict(seconds=sec,auditAndReplay=clock()-t))
 print(a,tests['tested'],obs['derived']['accepted'],obs['derived']['missing'],round(sec,2),round(clock()-t,2),flush=True)
if __name__=='__main__':
 pin(0)
 for a in sys.argv[1:]:derive(a)
