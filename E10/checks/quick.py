from pathlib import Path
import tempfile,subprocess as sp,sys,json,hashlib
assert __debug__
here=Path(__file__).resolve().parent
repo=here.parents[1]
def build(work):
    legacy=(repo/'E8/checks/review.cpp').read_text()
    src=(legacy[:legacy.index('int exhaustive(')].replace('../second.h','memory.h')+
        legacy[legacy.index('void controls(){'):legacy.index('void exercise(')])
    (work/'fixture.h').write_text(src)
    old=(repo/'E9/checks/worker.cpp').read_text()
    (work/'tree.h').write_text(old[old.index('using std::pair;'):old.index('int width(')])
    (work/'subject.h').write_text('#include "codec.h"\n')
def run(name,source,flags):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        build(p)
        exe=p/'check.exe'
        cmd=['clang++','-std=c++20','-I.', '-I'+tmp,'-I..',*flags,source,'-o',str(exe)]
        sp.run(cmd,cwd=here,check=True)
        r=sp.run([exe],text=True,cwd=here,capture_output=True,timeout=120)
        print(name,r.stdout,flush=True)
        if r.returncode or r.stderr:(here/(name+'.err')).write_text(r.stderr)
        assert not r.returncode and not r.stderr,r.stderr
        return r.stdout.splitlines()[1] if source=='tests.cpp' else None
if __name__=='__main__':
    run('codec','codec.cpp',['-O3','-march=native'])
    ref=run('tests','tests.cpp',['-O3','-march=native'])
    if '--brief' not in sys.argv:
        assert ref==run('release','tests.cpp',['-O3','-march=native','-DFAST10'])
        assert ref==run('scalar','tests.cpp',['-O2','-DCORE_PORTABLE'])
        assert ref==run('sanitized','tests.cpp',['-Wl,--stack,16777216','-O1','-DCORE_PORTABLE','-fsanitize=address,undefined','-fno-sanitize-recover=all'])
        run('codec-sanitized','codec.cpp',['-O1','-DCORE_PORTABLE','-fsanitize=address,undefined','-fno-sanitize-recover=all'])
