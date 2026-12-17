from core15 import *
from statistics import NormalDist
phi=NormalDist().cdf
def power():
 d=1/(1+10**(-.05))-.5
 for v in [.104,.136]:
    se=(v/1650)**.5
    for e in [0,10,20]:
        m=1/(1+10**(-e/400))-.5
        print(v,e,round(phi((d-m)/se-1.96)-phi((-d-m)/se+1.96),4),round(1-phi(1.96-m/se)+phi(-1.96-m/se),4))
if __name__=='__main__':
 if len(sys.argv)==1:power()
 else:
    tag=sys.argv[1]
    files=[p for p in sorted(here.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and 'games' not in p.parts and 'manifest' not in p.name and 'lock-' not in p.name]
    put('lock-'+tag+'.json',dict(utc=stamp(),base=sp.check_output(['git','rev-parse','HEAD'],text=True).strip(),files={str(p.relative_to(base).as_posix()):sha(p) for p in files}))
