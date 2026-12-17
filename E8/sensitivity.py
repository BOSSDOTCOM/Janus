"""Secondary diagnostics, compiled in isolation. Alter exchange values only or rescue direct checking moves."""
from pathlib import Path
import tempfile,sys,subprocess as sp
dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True)
s=Path('second.h').read_text()
swap=s[s.index('inline int swap_score'):s.index('struct NoEvents')]
adjusted=swap.replace('values[','orderValues[')
assert s.count('bool drop=g < -budget;')==1
with tempfile.TemporaryDirectory(dir='.') as td:
    p=Path(td)
    for label,bishop in [('even',320),('wider',340),('check',330)]:
        text=s.replace(swap,'constexpr int orderValues[]={100,320,'+str(bishop)+',500,900,0,0};\n'+adjusted)
        if label=='check':
            text=text.replace('bool drop=g < -budget;','bool drop=g < -budget && !core::in_check(core::play(b,m));')
        (p/'second.h').write_text(text.replace('../engine/tactical.h','../../engine/tactical.h'))
        for name in ('secondgames.h','secondrun.h','second.cpp'):
            (p/name).write_bytes(Path(name).read_bytes())
        exe=p/'audit.exe'
        sp.run(['clang++','-std=c++20','-O3','-march=native','-I.',p/'second.cpp','-o',exe],check=True)
        for arm,n in [('train',1024),('test',256),('replica',256)]:
            with (dest/(label+arm+'.csv')).open('xb') as stdout:
                sp.run([exe,arm,'4',str(n),'0','0','1,2'],stdout=stdout,check=True,timeout=90)
