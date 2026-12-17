"""Build unmodified and instrumented E9 subjects against independent exhaustive trees."""
from pathlib import Path
import sys,subprocess,tempfile,argparse,json,hashlib
assert __debug__
here=Path(__file__).resolve().parent
e9=here.parent
base=e9.parent
legacy=base/'E8/checks/review.cpp'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def legacy_parts():
    # Test fixtures, independent scalar evaluation and history counterexamples are unchanged.
    s=legacy.read_text()
    return (s[:s.index('int exhaustive(')].replace('../second.h','search.h')+
        'U bounds=0,interrupts=0,poisons=0;\n'+
        s[s.index('void controls(){'):s.index('void exercise(')])
def shadow(old):
    old=old.replace("return z.lo>=beta?z.lo:z.hi;","return v;")
    old=old.replace("certain[ply]=false;line.length=0;COUNT9(evidence.used++);","certain[ply]=false;line.length=0;COUNT9(evidence.used++);int v=z.lo>=beta?z.lo:z.hi;")
    for a,b in [('alpha' ,'0'),('initial','count')]:
        target='events.finish(ply,d,q,'+a+',beta,'+b+',startNode,stats.nodes);'
        assert old.count(target)==(2 if a=='alpha' else 1)
        old=old.replace(target,target+'if constexpr(requires{events.returned(*this,ply,d,q,'+a+',beta,v,line);})events.returned(*this,ply,d,q,'+a+',beta,v,line);')
    return old.replace('../engine/tactical.h','tactical.h')
def mutations():
    return [
        ('clock','b.half>=100','b.half>100'),
        ('mate','if(horizon||draw(ply)){','if(draw(ply))return done(0,0);if(horizon||draw(ply)){'),
        ('collision','f.hash==h&&core::rules::same_position(b,f.b)','f.hash==h'),
        ('position','||!(z.b==b)',''),
        ('threshold','b.half+d+q<8','b.half+d+q<=8'),
        ('depth','||z.d!=d',''),
        ('eval','||z.e!=evalMode',''),
        ('tt','if(slot->lo>=beta||slot->hi<=alpha){','if(true){'),
        ('bound','if(certain[ply]||v>initial)','if(true)'),
        ('false_exact','certain[ply]=backed&&searched==n;','certain[ply]=true;'),
        ('stand','certain[ply]=n==0;','certain[ply]=true;'),
        ('skip','if(insufficient&&!skip){','if(false){'),
        ('wrong_width','-alpha-width,-alpha','-alpha-width-1,-alpha'),
        ('principal','length=1+rest.length;','length=1;'),
        ('omission','int selected=-1,','if(n>1)--n;int selected=-1,'),
        ('phase','phase=1;','phase=0;'),
        ('resumption','pos==n&&postponed>=0','false'),
        ('compact','z.e==evalMode&&std::equal(trail,trail+ply,z.prefix)','z.e==evalMode'),
        ('restoration','if(v>best){best=v;selected=k;','path[ply].b.half++;if(v>best){best=v;selected=k;')]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('output')
    parser.add_argument('--quick',action='store_true')
    parser.add_argument('--fault',nargs='+')
    args=parser.parse_args()
    assert args.output.isidentifier()
    out=here/args.output
    out.mkdir(exist_ok=False)
    paths=[Path(__file__),here/'worker.cpp',legacy,base/'engine/tactical.h',base/'engine/board.h',
        e9/'search.h',e9/'queries.h',e9/'derived.h',base/'E7/data/reference.txt']
    def hashes():return {p.relative_to(base).as_posix():digest(p) for p in paths}
    orig=hashes()
    (out/'sources.json').write_text(json.dumps(orig,indent=2)+'\n')
    (out/'compiler.txt').write_bytes(subprocess.check_output(['clang++','--version']))
    def run(label,flags,alter=None):
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            p=Path(tmp)
            (p/'fixture.h').write_text(legacy_parts())
            if '-DOBSERVED' in flags:
                s=shadow((e9/'search.h').read_text())
                if alter:
                    old,new=alter
                    assert s.count(old)==1,(label,old)
                    s=s.replace(old,new)
                (p/'search.h').write_text(s)
            exe=p/'try.exe'
            cmd=['clang++','-std=c++20','-Wall','-Wextra',*flags,'-I',str(p),'-I','..','-I','../../engine','worker.cpp','-o',str(exe)]
            with (out/'commands.txt').open('a') as f:print(label,*cmd,file=f)
            c=subprocess.run(cmd,cwd=here,capture_output=True)
            if c.stderr:(out/(label+'.compile')).write_bytes(c.stderr)
            assert c.returncode==0,c.stderr[-1000:]
            r=subprocess.run([exe],cwd=here,capture_output=True,timeout=120)
            (out/(label+'.txt')).write_bytes(r.stdout.replace(b'\r\n',b'\n'))
            if r.stderr:(out/(label+'.stderr')).write_bytes(r.stderr)
            print(label,r.stdout.decode().splitlines()[-1:] or r.returncode,flush=True)
            if alter:assert r.returncode==1 and b'REJECT record' in r.stdout,(label,r.stderr[-500:])
            else:assert r.returncode==0 and b'PASS fixtures' in r.stdout and not r.stderr,(label,r.stderr[-500:])
            return None if alter else r.stdout.decode().splitlines()[1]
    normal=['-O3','-march=native']
    checks=['-O2','-DCORE_PORTABLE','-DOBSERVED']
    if not args.fault:
        primary=run('observed',checks)
        assert primary==run('native',normal)
        assert primary==run('fast',normal+['-DE9_FAST'])
        if not args.quick:
            assert primary==run('portable',['-O3','-DCORE_PORTABLE'])
            assert primary==run('ubsan',['-O1','-DCORE_PORTABLE','-DOBSERVED','-fsanitize=undefined','-fsanitize-trap=all'])
            assert primary==run('asan',['-O1','-DCORE_PORTABLE','-DOBSERVED','-fsanitize=address','-fno-omit-frame-pointer'])
    if not args.quick:
        for label,old,new in mutations():
            if not args.fault or label in args.fault:run(label,checks,(old,new))
    assert orig==hashes(),'recheck after source edit'
    print('PASS requested checks and unchanged inputs')
if __name__=='__main__':main()
