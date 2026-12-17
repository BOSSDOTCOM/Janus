"""Native and portable UBSan-trap and checked C++ array preflight."""
from challenge import *
def safety():
 pin(0)
 path=O/'trialK-10.jn'
 x=Model(path)
 assert sha(path)==obj('checks/adversary.json')['model']
 opts=['-O2','-fsanitize=undefined,bounds','-fsanitize-trap=all','-D_LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_EXTENSIVE','-lbcrypt']
 a=corpus();rep={}
 for p in (False,True):
    exe=O/'sanitize.exe'
    build('E20/parity.cpp',exe,*opts,portable=p)
    q=static_test(a,path,True,exe)
    assert q==obj('checks/adversary.json')['state']
    d=O/'guarded';generate(d)
    e=d/'safe.exe'
    build(d/'uci.cpp',e,f'-DWIDTH={x.w}',f'-DBUCKETS={x.b}','-DPOLICY=2','-Wno-unused-parameter',*opts,portable=p)
    r=stress_queries([e],path,3)
    rep['portable' if p else 'native']=dict(state=q,search=r)
    print(p,q['edges'],r,flush=True)
 # Verify that signed overflow really traps in this harness.
 f=O/'badarith.cpp';f.write_text('int main(int argc,char**){volatile int x=2147483647; return (x+argc)==0;}')
 build(f,exe,*opts)
 rc=sp.run([exe]).returncode
 assert rc not in (0,1)
 put('checks/sanitizer.json',dict(trap=rc,flags=opts,results=rep))
if __name__=='__main__':safety()
