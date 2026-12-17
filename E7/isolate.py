"""Which individual ply-two near-even exchanges drive the training tail?
Hold prefix fixed. Take a census on the original trajectory then change one
move identity across every occurrence. No combined-savings interpretation."""
from pathlib import Path
import tempfile,subprocess as sp,sys,csv
assert __debug__
source=Path('../engine/search.h').read_text()
old='w+=g<0?-5000000+g:g;'
assert source.count(old)==1
new="""if(ply==2&&g<0&&g>=-10){
    ++seen[k];
    if(k==promote||promote==-2)w+=5000000;
}
w+=g<0?-5000000+g:g;"""
code="""
#include "experiment.h"
using namespace e7;
int main(){
    initialize();
    cout<<"move,occurrences,score,root,visits\\n";
    for(auto& g:read("train"))if(g.id=="16bf6df995b14fc2"){
        auto test=[&](int id){
            Search s(g.path,combined|see);
            promote=id;
            fill_n(seen,32768,0);
            s.search(1);s.search(2);
            Report r;r.answer=s.search(4);verify(g.path,r);
            need(r.answer.value==231,"decision");
            cout<<id<<','<<(id<0?accumulate(seen,seen+32768,0):seen[id])<<','<<r.answer.value<<','<<head(r.answer)<<','<<s.stats.nodes<<'\\n';
        };
        test(-1);
        vector<int> keys;
        for(int i=0;i<32768;i++)if(seen[i])keys.push_back(i);
        need(keys.size()<=32,"budget");
        test(-2);
        for(int k:keys)test(k);
    }
}
"""
with tempfile.TemporaryDirectory() as td:
    p=Path(td);exe=p/'site.exe'
    (p/'search.h').write_text('inline int seen[32768],promote;\n'+source.replace(old,new))
    (p/'experiment.h').write_text(Path('experiment.h').read_text().replace('../engine/search.h','search.h'))
    (p/'isolate.cpp').write_text(code)
    sp.run(['clang++','-std=c++20','-O3','-march=native','-I../engine',p/'isolate.cpp','-o',exe],check=True)
    raw=sp.check_output([exe],timeout=20)
    rows=list(csv.DictReader(raw.decode().splitlines()))
    assert rows[0]['visits']=='658970'
    Path(sys.argv[1]).write_bytes(raw)
    print(raw.decode())
