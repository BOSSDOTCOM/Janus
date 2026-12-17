"""Compile one expendable checker with switchable injected errors and verify sensitivity."""
import tempfile,subprocess as sp,os,shutil
from pathlib import Path
assert __debug__
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    for f in ['bench.cpp','metrics.h','traverse.h','core.h','plans.h','positions.txt','roots.txt','qexpected.txt']:shutil.copy2(f,d/f)
    def edit(f,a,b):
        path=d/f
        s=path.read_text()
        assert s.count(a)==1,a
        path.write_text(s.replace(a,b))
    edit('bench.cpp','#include "traverse.h"','inline int fault=0;\n#include "traverse.h"')
    edit('bench.cpp','prepare();inputs();','fault=atoi(getenv("E5_INJECT"));prepare();inputs();')
    edit('traverse.h','auto found=sortedset(b);','auto found=sortedset(b); if(fault==1&&found.size())found.erase(0,1);')
    edit('traverse.h','if constexpr(V)require(child==play(root,moves[i]),','if(fault==2)child.rights^=1; if constexpr(V)require(child==play(root,moves[i]),')
    edit('metrics.h','else dirty[f]|=dependency[f][s];','else if(fault!=3)dirty[f]|=dependency[f][s];')
    edit('metrics.h','res.add(combined<R>(f,s,occ(b),b.colors[c],b.colors[1-c]));',
         'res.add(combined<R>(f,s,occ(b),b.colors[c],fault==4?b.colors[c]:b.colors[1-c]));')
    edit('traverse.h','auto e=r.expected[i];','auto e=r.expected[i];if(fault==5)stats.score++;if(fault==6)stats.nodes++;')
    edit('metrics.h','return v;\n}', 'return fault==7?v+1:v;\n}')
    edit('metrics.h','assert(factor(m,f,s,o)==popcount(a));','if(factor(m,f,s,o)!=popcount(a))throw std::runtime_error("factor mismatch");')
    edit('bench.cpp','int main(int argc,char**argv){','int main(int argc,char**argv)try{')
    with open(d/'bench.cpp','a') as o:o.write('\ncatch(const std::exception&e){std::cerr<<e.what()<<"\\n";return 42;}\n')
    sp.run(['clang++','-std=c++20','-O1','-march=native','bench.cpp','-o','probe.exe'],cwd=d,check=True)
    for f in range(8):
        r=sp.run([d/'probe.exe','check'],cwd=d,env=dict(os.environ,E5_INJECT=str(f)),stdout=sp.DEVNULL,stderr=sp.PIPE,timeout=90)
        print(f,r.returncode,r.stderr.decode().strip().splitlines()[-1])
        if not f:assert r.returncode==0
        else:assert r.returncode==42
