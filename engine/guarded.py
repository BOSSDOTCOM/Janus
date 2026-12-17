"""Build the opt-in E8 driver without modifying the archived E7 header or CLI."""
from pathlib import Path
import hashlib,sys,subprocess as sp
engine=Path(__file__).resolve().parent
out=engine.parent/'out'/'guarded'
def generate():
    out.mkdir(parents=True,exist_ok=True)
    raw=(engine/'search.h').read_bytes()
    if hashlib.sha256(raw).hexdigest()!='3ec229063c32e8dd98fcdb616ac4779d59eb280a0fbc0bbb4323ccca7443f4cf':
        raise ValueError('Revalidate the ordering integration for the changed search contract')
    s=raw.decode().replace('#include "tactical.h"','#include "admission.h"')
    # The two substitutions are local to ordering. Preserve the old explicit SEE flag.
    start=s.index('        if((flags&cap)')
    stop=s.index('        if(flags&killer)',start)
    original=s[start:stop]
    s=s[:start]+original.replace('            int v=', '            if(!(flags&see))return admission::capture_score(b,m);\n            int v=')+s[stop:]
    old='return (flags&history)?hist[b.side][k/8]:0;'
    assert s.count(old)==1
    s=s.replace(old,'return (flags&history)?admission::quiet_score(hist[b.side][k/8]):0;')
    (out/'search.h').write_text(s)
    (out/'full.cpp').write_bytes((engine/'full.cpp').read_bytes())
if __name__=='__main__':
    if sys.argv[1:] not in ([],['--native']):sys.exit('Use guarded.py [--native]')
    generate()
    mode='-march=native' if '--native' in sys.argv else '-DCORE_PORTABLE'
    sp.run(['clang++','-std=c++20','-O3',mode,'-Wall','-Wextra','-I'+str(engine),out/'full.cpp','-o',out/'janus-full.exe'],check=True)
