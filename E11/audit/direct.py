"""Challenge the new permission from the full E9 preimage, with an EP move oracle."""
from pathlib import Path
import subprocess as sp,sys,csv
out=Path('../out/e11')
s=Path('../engine/proof.h').read_text().replace('namespace janus::proof','namespace janus::test11')
a=s.index('        if(x.ply!=');b=s.index('    int priority',a)
s=s[:a]+'''        if(x.q!=q||p!=x.ply||d!=x.depth)return false;
        if(std::equal(trail,trail+p,x.trail))return true;
        Board prior=x.board;
        if(std::max(prior.half,b.half)+q+d>=8)return false;
        auto legal=[](const Board& pos){
            if(pos.ep<0)return -1;
            Move v[256];int n=core::generate(pos,v);
            for(int j=0;j<n;j++)if(v[j].special==1)return v[j].to;
            return -1;
        };
        if(legal(b)!=legal(prior))return false;
        prior.ep=b.ep;prior.half=b.half;
        return b==prior;
    }
'''+s[b:]
(out/'direct.h').write_text(s)
(out/'direct.cpp').write_text("""#include "direct.h"
#include "games.h"
using namespace e8;
int main(){
 initialize();
 for(std::string a:{"test","replica"}){
  auto games=read(a);
  for(auto [d,n,ev]:{std::tuple{6,48,0},std::tuple{7,4,0},std::tuple{6,8,1}}){
   for(int i=0;i<n;i++){
    auto& g=games[i];auto r=test11::solve(g.path,d,1,ev);
    std::cout<<a<<(ev?"alt":std::to_string(d))<<','<<g.id<<','<<r.answer.value<<','<<r.visits<<',';
    for(int j=0;j<r.answer.line.length;j++)std::cout<<r.answer.line.moves[j]<<'.';
    std::cout<<std::endl;
   }
  }
 }
}""")
exe=out/'direct.exe'
sp.run(['clang++','-std=c++20','-DCORE_PORTABLE','-O3','-I../engine','-I../E10',str(out/'direct.cpp'),'-o',str(exe)],check=True)
z=sp.check_output([str(exe)],timeout=180,text=True)
folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path('raw')
assert len(z.splitlines())==120
for line in z.splitlines():
 arm,game,v,n,pv=line.split(',')
 t,=[x for x in csv.DictReader(open(folder/(arm+'.csv'))) if x['game']==game and x['m']=='15' and x['slots']=='1024']
 assert (t['value'],t['n'],t['pv'])==(v,n,pv)
print('sample,game,value,n,pv')
print(z,end='')
