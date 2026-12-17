"""Compile experimental defects only in a disposable directory."""
import tempfile,subprocess as sp,os,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    shutil.copytree(here.parents[1]/'engine',work/'engine')
    folder=work/'E6'/'bench'
    folder.mkdir(parents=True)
    for name in ['schedules.h','derived.h','trial.cpp']:shutil.copy2(here/name,folder/name)
    def change(p,a,b):
        text=p.read_text()
        assert text.count(a)==1,a
        p.write_text(text.replace(a,b))
    f=folder/'trial.cpp';s=folder/'schedules.h';h=work/'engine'/'tactical.h'
    change(f,'#define NOMINMAX','#define NOMINMAX\n#include <cstdlib>\nint defect=std::atoi(std::getenv("DEFECT"));')
    change(s,'COUNT(proofs);\n    if constexpr','COUNT(proofs); if(defect==1)return true;\n    if constexpr')
    change(s,'if(open&&checks)return 1;','if(open&&checks)return defect==2?2:1;')
    change(h,'return key(m)-32768','return (defect==3?32767-key(m):key(m))-32768')
    change(h,'if(best>=hi)return finish(best,1);','if(best>=hi&&defect!=4)return finish(best,1);')
    change(s,'if(at==n)return false;','if(at==n||(defect==5&&at==1))return false;')
    change(s,'if(core::geometry::attackers(z,','if(defect!=6&&core::geometry::attackers(z,')
    change(s,'if(hint&candidates&safe)','if((defect==7 && !checks && !candidates) || (hint&candidates&safe))')
    exe=work/'mutants.exe'
    sp.run(['clang++','-std=c++20','-O1','-march=native','-DMARK',str(f),'-o',str(exe)],check=True)
    for i in range(8):
        p=sp.run([exe],stdout=sp.DEVNULL,stderr=sp.PIPE,env=dict(os.environ,DEFECT=str(i)),cwd=here.parent)
        print(i,p.returncode,p.stderr.decode().strip())
        assert p.returncode==int(i>0)
