"""Optional Janus E11 build. Reuse the validated E10 worker and CLI."""
from pathlib import Path
import hashlib,sys,subprocess as sp
engine=Path(__file__).resolve().parent.parent/'engine'
out=engine.parent/'out'/'recognition'
def generate():
 out.mkdir(exist_ok=True,parents=True)
 for name,digest in [('compact.h','ef60e6978e7c6f05bcb9040f543308f808c9da6abc6b7d18e4cbf95ac532e4e6'),('board.h','0177097dd95adc9ea51a953d8ffb2072a6dcdb9ba4afe35ffe9efcece99cd8d1')]:
  if hashlib.sha256((engine/name).read_bytes()).hexdigest()!=digest:
   raise ValueError('Recheck history and EP proof before using the changed engine')
 s=(engine/'compact.h').read_text().replace('compact_proof','recognition').replace('Janus E10','Janus E11')
 s=s.replace('int q,int evaluation)','int q,int evaluation,int slots)').replace('cache(1024)','cache(slots)')
 s=s.replace('int evaluation=0){','int evaluation=0,int slots=1024){\n    if(slots<1)throw std::invalid_argument("positive slot count required");')
 s=s.replace('Worker(history,q,evaluation)','Worker(history,q,evaluation,slots)')
 s=s.replace('inline Board replay(Board b,const Slot& rec,int p){','inline Board replay(Board b,const Slot& rec,int p,int first){')
 s=s.replace('for(int i=0;i<p;i++){','for(int i=first;i<p;i++){')
 s=s.replace('if(slot&&compatible(*slot,p,d,q)){','if(slot&&(slot->upper<=a||slot->lower>=b)&&compatible(*slot,p,d,q)){')
 old='return f.b.half<8-d-q&&replay(state.path[0].b,rec,p)==f.b;'
 if s.count(old)!=1:raise ValueError('unexpected validation contract')
 s=s.replace(old,'''// E11/Math.md. Both clocks must exclude all history draws.
        if(f.b.half>=8-d-q)return false;
        Board prior=replay(state.path[j].b,rec,p,j);
        if(prior.half>=8-d-q)return false;
        return core::rules::same_position(f.b,prior);''')
 (out/'recognition.h').write_bytes(s.encode())
 s=(engine/'compact.cpp').read_text().replace('compact.h','recognition.h').replace('compact_proof','recognition').replace('janus-compact','janus-recognize')
 (out/'cli.cpp').write_bytes(s.encode())
if __name__=='__main__':
 if sys.argv[1:] not in ([],['--native']):sys.exit('Use recognize.py [--native]')
 generate()
 sp.run(['clang++','-std=c++20','-O3','-march=native' if '--native' in sys.argv else '-DCORE_PORTABLE','-I'+str(engine),out/'cli.cpp','-o',out/'janus-recognize.exe'],check=True)
