"""Derive a minimal interruption suite covering observed lifecycle sites.
Run at the repository root. No instrumentation in production."""
from pathlib import Path
import subprocess as sp,sys,json,itertools
root=Path(__file__).resolve().parents[1]
src=root/'engine/v01'
out=root/'out/interrupt'
out.mkdir(exist_ok=True,parents=True)
s=(src/'play.h').read_text()
sites=['++count;','auto check=core::checkers(board);','if(!d&&!check){','auto& hint=','Reply r=request(','if constexpr(Inspect)++trace.retries;','if(!compatible(*slot','slot->remember(','if(line.length)bestMove','publish(out.str());']
# Insert only inside the study copy.
s=s.replace('struct Stop {};','''struct Stop {};
inline int event,cut,mask,first[12];
inline void mark(int k){if(!(mask&(1<<k)))first[k]=event+1;mask|=1<<k;if(++event==cut)throw Stop{};}''')
for i,pos in enumerate(sites):
 assert pos in s
 s=s.replace(pos,f'mark({i});'+pos,1)
s=s.replace('if(!n&&(d||check','if(!d)mark(10);if(!n&&(d||check')
s=s.replace('if(slot->upper<=a)return','mark(11);if(slot->upper<=a)return')
(out/'watch.h').write_text(s)
(out/'check.cpp').write_text('''#include "watch.h"
namespace janus::play {
int published;
void publish(const std::string&){++published;}
}
int main(){
 using namespace janus::play;
 using namespace janus;
 initialize();
 int x;
 std::string line;
 while(std::cin>>x&&std::getline(std::cin,line)){
    Job j;
    j.depth=4;
    j.config.slots=4092;
    j.past=full::start(core::parse(line));auto before=j.past.back().b;
    Move legal[256];int n=core::generate(before,legal);
    int move=key(legal[0]);
    cut=x;published=event=mask=0;std::fill_n(first,12,0);
    std::make_unique<Worker<false>>(j)->execute(move);
    bool found=false;for(int i=0;i<n;i++)found|=key(legal[i])==move;
    if(!found||!(j.past.back().b==before))return 2;
    std::cout<<mask<<" "<<event<<" "<<published<<" "<<uci(move);
    if(!x)for(auto n:first)std::cout<<" "<<n;
    std::cout<<"\\n";
 }
}''')
exe=out/'watch.exe'
sp.run(['clang++','-O2','-std=c++20','-DCORE_PORTABLE','-I'+str(src),out/'check.cpp','-o',exe],check=True)
roots=[x['fen'] for x in json.loads((root/'E12/openings.json').read_text())['records_selected'][:16]]
def run(pairs):
 data=''.join(str(n)+' '+roots[i]+'\n' for i,n in pairs)
 return [l.split() for l in sp.check_output([exe],input=data,text=True).splitlines()]
full=run([(i,0) for i in range(len(roots))])
# Candidate stops span entry, logarithmic points and whole-run quantiles.
pairs=[(i,n) for i,r in enumerate(full) for n in sorted(set([1,3,8,16,64,255]+[max(1,int(r[1])*k//16) for k in range(1,17)]))]
pairs.extend((i,int(n)) for i,r in enumerate(full) for n in r[4:] if int(n))
# Record the actual stop site, not merely sites encountered earlier.
(out/'watch.h').write_text(s.replace('if(++event==cut)throw Stop{};','if(++event==cut){mask=1<<k;throw Stop{};}'))
sp.run(['clang++','-O2','-std=c++20','-DCORE_PORTABLE','-I'+str(src),out/'check.cpp','-o',exe],check=True)
suite={}
for (i,n),(mask,count,pub,move) in zip(pairs,run(pairs),strict=True):
 assert int(count)==n and int(mask).bit_count()==1
 site=int(mask).bit_length()-1
 if site not in suite or n<suite[site][1]:suite[site]=[i,n,int(pub),move]
assert full==run([(i,0) for i in range(len(roots))])
print('events',len(pairs),'minimum one cut per distinct site',len(suite))
print(json.dumps(suite,sort_keys=True))
