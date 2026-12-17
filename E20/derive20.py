"""After evidence lock only. Recompute the principal studies and verification views.
Stops on an error. Individual commands check identical outputs on re-entry.
"""
from util20 import *
import datetime as dt
order=['compare20.py evaluate','clock20.py score','journey20.py f00','advice20.py','deadline20.py',
       'staticreport.py','freereport.py','costreport.py','routesreport.py','interaction20.py',
       'tapereport.py','tinybench20.py report','grain20.py']
def main():
    if sys.flags.optimize or not (R/'lock-evidence.json').is_file():raise RuntimeError('evidence lock and enabled assertions are required')
    pin(0)
    subset=order if len(sys.argv)==1 else [k for k in order if k.split('.')[0] in sys.argv[1:]]
    if len(sys.argv)>1:assert len(subset)==len(sys.argv)-1
    t=clock()
    for step in subset:
        print(utc(),'BEGIN',step,round(clock()-t,3),flush=True)
        status=sp.run([sys.executable,'-B',*('E20/'+step).split()]).returncode
        if status:raise SystemExit(f'{utc()} {step} failed with {status}')
        print(utc(),'DONE',step,round(clock()-t,3),flush=True)
    print('PASS',len(subset),'analyses',round(clock()-t,3),'seconds',flush=True)
if __name__=='__main__':main()