"""Counterexample to removing deferred retries after the first mutation suite missed it."""
from pathlib import Path
import tempfile,subprocess
assert __debug__
here=Path(__file__).resolve().parent
parent=here.parent
with tempfile.TemporaryDirectory(dir=here) as temp:
    p=Path(temp)
    source=(parent/'search.h').read_text().replace('../engine/tactical.h','tactical.h')
    assert source.count('pos==n&&postponed>=0')==1
    (p/'search.h').write_text(source.replace('pos==n&&postponed>=0','false'))
    for f in ('games.h','run.h'):(p/f).write_bytes((parent/f).read_bytes())
    (p/'bad.cpp').write_text(r'''
#include "run.h"
using namespace e8;
int main(){
    initialize();
    NoEvents none;
    auto games=read("train");
    for(int d: {2,3,4})for(int j=0;j<32;j++){
        auto a=run(games[j],d,0,0,1,none);
        auto b=run(games[j],d,18,0,1,none);
        if(a.a.value!=b.a.value){
            cout<<"REJECT train "<<j<<" "<<games[j].id<<" D"<<d<<" Q1 guarded AB "<<a.a.value<<" key "<<head(a.a)<<" mutated deferred "<<b.a.value<<" key "<<head(b.a)<<endl;
            return 1;
        }
    }
    return 0;
}
''')
    exe=p/'bad.exe'
    subprocess.run(['clang++','-std=c++20','-O2','-DCORE_PORTABLE','-I.','-I../engine',p/'bad.cpp','-o',exe],cwd=parent,check=True)
    c=subprocess.run([exe],cwd=parent,capture_output=True)
    print(c.stdout.decode().strip())
    assert c.returncode==1 and c.stdout.startswith(b'REJECT train'),c.stderr
