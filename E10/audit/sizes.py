"""Independent structural checks for development clocks and size records."""
from ledger import *
import subprocess as sp
import tempfile
home=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as name:
    exe=Path(name)/'audit.exe'
    for typ,fl in [('fast',['-DFAST10']),('diag',[])]:
        sp.run(['clang++','-O3','-std=c++20','-march=native',*fl,'audit/layout.cpp','-o',exe],cwd=base,check=True)
        print(typ,sp.check_output([exe],cwd=base,text=True))
    sp.run(['clang++','-O3','-std=c++20','-march=native','-Wl,--stack,8388608','lab.cpp','-o',exe],cwd=base,check=True)
    verify=[]
    for arm,n,methods in [('oldreplica',24,'6'),('oldtest',32,'99,1:89,2:89,4:409,5:682,'+','.join(str(m)+':680' for m in range(14,22))+',22,24,6,7,9')]:
        z=sp.check_output([exe,'stat',arm,str(n),'5','0','0',methods,'777','1'],cwd=base,text=True,timeout=120)
        lines=z.splitlines()
        assert len(lines)==1+n*len(methods.split(','))
        verify.extend([line.rsplit(',',1)[0] for line in lines[bool(verify):]])
    fn=home/'recheck.csv'
    data=('\n'.join(verify)+'\n').encode()
    if fn.exists():assert data==fn.read_bytes()
    else:fn.write_bytes(data)
    print('development signatures',len(verify)-1,sha256(data).hexdigest())
