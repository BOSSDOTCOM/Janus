"""Post hoc training-only mechanism check. Alter ranking in a disposable header.
No historical results are updated. Price in visits only, no time qualification."""
from pathlib import Path
import tempfile,subprocess as sp,sys,csv
assert __debug__
source=Path('../engine/search.h').read_text()
old='w+=g<0?-5000000+g:g;'
assert source.count(old)==1
# A zero-crossing orders a capture after all quiets. Restore near-even
# exchanges to the normal capture score, at selected plies only.
new='if(g < -10 || (g<0 && !((1<<ply)&restore)))w+=-5000000+g;else w+=g;'
code="""
#include "experiment.h"
using namespace e7;
struct Audit:NoEvents{
    int first=-1,reply=-1,rank=-1,exchange=9999;
    U spent=0;
    void before(const Board& b,int ply,int,int,int,int,int i,Move m,U){
        if(!ply&&key(m)==17104){
            rank=i;exchange=swap_score(b,m);
        }
    }
    void after(int ply,int m,int i,int,U a,U b,int r){
        if(!ply&&!i){first=m;reply=r;spent=b-a;}
    }
};
int main(){
    initialize();Model blank;
    cout<<"game,mask,score,key,nodes,price,first,reply,spent,rank17104,swap17104\\n";
    for(auto& g:read("train")){
        NoEvents empty;auto ref=solve(g.path,4,0,Skip,blank,empty);
        for(int m:{0,1,2,4,8,5,10,15}){
            if(m&&m!=15&&g.id!="16bf6df995b14fc2")continue;
            restore=m;
            Search s(g.path,combined|see);
            s.search(1);s.search(2);
            Audit obs;Report r;
            r.answer=s.iteration(4,-infinity,infinity,obs);verify(g.path,r);
            need(r.answer.value==ref.answer.value,"score");
            cout<<g.id<<','<<m<<','<<r.answer.value<<','<<head(r.answer)<<','<<s.stats.nodes<<','<<s.stats.exchanges<<','<<obs.first<<','<<obs.reply<<','<<obs.spent<<','<<obs.rank<<','<<obs.exchange<<'\\n';
        }
    }
}
"""
expected={r['game']:int(r['seeSkip']) for r in csv.DictReader(open('analysis/attribution.csv')) if r['d']=='4'}
with tempfile.TemporaryDirectory() as td:
    p=Path(td);exe=p/'tail.exe'
    (p/'search.h').write_text('inline int restore=0;\n'+source.replace(old,new))
    (p/'experiment.h').write_text(Path('experiment.h').read_text().replace('../engine/search.h','search.h'))
    (p/'tail.cpp').write_text(code)
    sp.run(['clang++','-std=c++20','-O3','-march=native','-I../engine',p/'tail.cpp','-o',exe],check=True)
    raw=sp.check_output([exe],timeout=60)
    rows=list(csv.DictReader(raw.decode().splitlines()))
    original={r['game']:int(r['nodes']) for r in rows if r['mask']=='0'}
    assert original==expected and len(rows)==262
    Path(sys.argv[1]).write_bytes(raw)
    for m in ('0','15'):
        print(m,sum(int(r['nodes']) for r in rows if r['mask']==m))
