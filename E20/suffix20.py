"""Full-window final iteration at an imposed prefix. Zero full plies means ordinary Q4, no stand pat while checked."""
from contexts import *
def suffixfiles():
 from build20 import replace
 pin(0); hashes={}
 for k in OBS0:
    name=available('pilot0',k)
    d=O/('diagnostic-'+name)
    src=(d/'private.cpp').read_text()
    w=replace(src,'if(j.depth<1||','if(j.depth<0||')
    (d/'suffix.cpp').write_bytes(w.encode())
    args=[]
    if k!='H':
        size,b=families[name]
        args=['-DHAS_MODEL','-lbcrypt',f'-DBUCKETS={b}']
        if size>2:args+=['-DNN',f'-DWIDTH={size}','-DPOLICY=1']
        else:args.append(f'-DTERMS={size-1}')
    f=d/'suffix.exe'
    hashes[k]=build(d/'suffix.cpp',f,*args,'-Wno-unused-parameter')
    print(k,hashes[k][:12],flush=True)
 put('verification/suffix.json',hashes)
OBS0=PLAY+['MatchedLinear']
class Suffix(One):
 def __init__(self,a,k):
    key=available(a,k);e=singles_path(key).parent/'suffix.exe'
    assert sha(e)==obj('verification/suffix.json')[k]
    target='H' if k=='H' else model(file(a,k)).id
    args=[] if k=='H' else [file(a,k),target]
    self.p=sp.Popen([e,*args],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
    assert self.p.stdout.readline().strip().split()[0]==target
if __name__=='__main__':suffixfiles()
