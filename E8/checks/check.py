"""Reproduce the E8 independent acceptance checks. No timing and no edits to the kernel."""
from pathlib import Path
import argparse,hashlib,subprocess,sys,tempfile,json
here=Path(__file__).resolve().parent
base=here.parent.parent
engine=base/'engine'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def builds():
    return {'native':['-O3','-march=native'],'portable':['-O3','-DCORE_PORTABLE'],
            'ubsan':['-O1','-DCORE_PORTABLE','-fsanitize=undefined','-fsanitize-trap=all'],
            'asan':['-O1','-DCORE_PORTABLE','-fsanitize=address','-fno-omit-frame-pointer']}
def faults():
    # Only shadow headers are modified. Tests must reject via a check, not an abort or a failed compilation.
    return [
      ('tt_score','search.h','hint=entry.move;stats.hits++;','hint=entry.move;stats.hits++;return done(27182,0);'),
      ('collision','search.h','f.hash==h&&core::rules::same_position(b,f.b)&&++n==3','f.hash==h&&++n==3'),
      ('clock','search.h','if(b.half>=100||','if(b.half>100||'),
      ('mate_priority','search.h','if(horizon||draw(ply)){','if(draw(ply))return done(0,0);if(horizon||draw(ply)){'),
      ('stale_hash','search.h','child.hash=core::rules::update_key(h,b,m,child.b);','child.hash=h;'),
      ('bound','search.h','previous=r.line;return r;','if(beta-alpha==1)r.value=31000;previous=r.line;return r;'),
      ('pv_loss','search.h','length=1+rest.length;','length=1;'),
      ('attack_sum','tactical.h','count_table[i]=std::popcount(core::geometry::attacks[i]);','count_table[i]=0;'),
      ('attack_mask','board.h','((a[2]|a[4])&slide(1,target,occupied))','(a[2]&slide(1,target,occupied))'),
      ('root_damage','search.h','events.after(ply,k,i,v,','if(!ply)path[0].b.half++;events.after(ply,k,i,v,'),
      ('skip_redo','search.h','if(v>alpha&&v<beta){','if(false){'),
      ('wrong_scout','search.h','-alpha-1,-alpha','-alpha,-alpha+1'),
      ('stale_ray','search.h','value++;','value+=2;'),
      ('alarm','search.h','mode==7?8u:64u','mode==7?8000u:64000u'),
      ('omitted_move','search.h','int pending=-1;','if(d&&n>1)--n;int pending=-1;'),
    ]
def check(ok,*reason):
    if not ok:raise RuntimeError(reason)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--modes',nargs='+',choices=list(builds()),default=list(builds()))
    parser.add_argument('--no-faults',action='store_true')
    parser.add_argument('--output',default='replay')
    args=parser.parse_args()
    check(args.output.isidentifier(),'use a single fresh alphanumeric directory name')
    out=here/args.output
    out.mkdir(parents=True,exist_ok=False)
    paths=[here.parent/'search.h',here.parent/'rules.h',engine/'board.h',engine/'tactical.h',here/'check.cpp',here/'check.py',base/'E7'/'data'/'reference.txt']
    hashes={p.relative_to(base).as_posix():digest(p) for p in paths}
    (out/'sources.json').write_text(json.dumps(hashes,indent=2)+'\n')
    (out/'compiler.txt').write_bytes(subprocess.check_output(['clang++','--version']))
    def one(label,mode,mutant=None):
        with tempfile.TemporaryDirectory(dir=out) as scratch:
            work=Path(scratch)
            exe=work/('probe.exe' if sys.platform=='win32' else 'probe')
            cmd=['clang++','-std=c++20','-Wall','-Wextra',*builds()[mode]]
            if mutant:
                file,old,new=mutant
                for header in paths[:4]:
                    text=header.read_text().replace('../engine/tactical.h','tactical.h')
                    if header.name==file:
                        check(text.count(old)==1,'mutation mismatch',label)
                        text=text.replace(old,new)
                    (work/header.name).write_text(text)
                cmd+=['-DSUBJECT="search.h"','-I',str(work)]
            cmd+=['check.cpp','-o',str(exe)]
            with open(out/'commands.txt','a') as log:print(label,*cmd,file=log)
            result=subprocess.run(cmd,cwd=here,capture_output=True)
            if result.stderr:(out/(label+'.compile')).write_bytes(result.stderr)
            check(result.returncode==0,label,'build',result.stderr[-500:])
            p=subprocess.run([str(exe)],cwd=here,capture_output=True,timeout=90)
            answer=p.stdout.replace(b'\r\n',b'\n')
            (out/(label+'.txt')).write_bytes(answer)
            if p.stderr:(out/(label+'.stderr')).write_bytes(p.stderr)
            if mutant:
                check(p.returncode==1 and b'REJECT record ' in answer,label,'mutant escaped or crashed',p.returncode,answer[-300:])
            else:
                check(p.returncode==0 and b'PASS reference 66' in answer and not p.stderr,label,p.returncode,answer[-300:],p.stderr[-500:])
            print(label,answer.decode().splitlines()[-1],flush=True)
            return answer
    baseline=None
    for mode in args.modes:
        answer=one(mode,mode)
        if baseline is None:baseline=answer;print(answer.decode(),flush=True)
        else:check(baseline==answer,mode,'cross-build drift')
    if not args.no_faults:
        for name,*spec in faults():one(name,'portable',spec)
    check(hashes=={p.relative_to(base).as_posix():digest(p) for p in paths},'input changed during verification')
    print('PASS unchanged inputs and all requested comparisons')
if __name__=='__main__':main()
