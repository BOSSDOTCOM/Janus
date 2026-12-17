"""Acquisition driver. Explicit stages only. Append observations never rewrite."""
from core15 import *
stages={
 'dev':['reduced.py','train15.py dev','development.py','measure.py pilot:80','contrasts.py pilot','lineage.py books'],
 'train':['train15.py screen select label fit','build15.py','verify15.py','credit.py replay:1000 synth'],
 'mechanism':['measure.py m1:240 m2:240','contrasts.py m1 m2'],
 'learning':['measure.py l1:200 l2:200','credit.py l1:200 l2:200 l1 l2'],
 'matches':['arena.py BTFT BTH FTH'],
 'analyze':['score.py learned','lineage.py','mutations.py','audit.py','render.py']
}
for phase in sys.argv[1:]:
 for args in stages[phase]:
    t=time.perf_counter()
    print(stamp(),args,flush=True)
    sp.run([sys.executable,'-B','E15/'+args.split()[0],*args.split()[1:]],check=True)
    print(stamp(),args,round(time.perf_counter()-t,2),'seconds',flush=True)
