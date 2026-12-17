#define NOMINMAX
#include <windows.h>
#include "../E7/experiment.h"
#include "../out/guarded/compact.h"
using namespace e7;
struct Root{string id;Path old;janus::compact::Path fresh;};
template<class Worker,class Input> __declspec(noinline) array<U,3> decision(const Input&p){
    Worker s(p);
    s.search(1);s.search(2);
    auto r=s.search(4);
    return {U(unsigned(r.value)),s.stats.nodes,U(r.line.moves[0])};
}
template<bool New> __declspec(noinline) U sweep(const vector<Root>& roots){
    U h=0;
    for(auto& g:roots){
        array<U,3> r;
        if constexpr(New)r=decision<janus::compact::Search>(g.fresh);
        else r=decision<Search>(g.old);
        h=h*65537+r[0]+17*r[1]+r[2];
    }
    return h;
}
int main(){
    need(SetThreadAffinityMask(GetCurrentThread(),16)!=0,"affinity");initialize();
    vector<Root> roots;
    for(auto& g:read("train")){
        roots.push_back({g.id,g.path,{}});
        for(auto& a:g.path)roots.back().fresh.push_back({a.b,a.hash});
        if(roots.size()==256)break;
    }
    string game;U score,a,b,x,y;
    for(auto&g:roots){
        need(bool(cin>>game>>score>>a>>b>>x>>y)&&g.id==game,"preflight");
        need(decision<Search>(g.old)==array<U,3>{score,a,x},"old");
        need(decision<janus::compact::Search>(g.fresh)==array<U,3>{score,b,y},"fresh");
    }
    const U truth[]={sweep<false>(roots),sweep<true>(roots)};
    cout<<"round,kind,leg,label,ns,digest\n";
    for(int r=-1;r<4;r++)for(int i=0;i<2;i++){
        bool ab=bool(i^(r&1));
        for(int j=0;j<4;j++){
            bool second=bool(j==1||j==2)^bool((r+ab)&1);
            auto begin=clock_ns();
            auto h=(ab&&second?sweep<true>:sweep<false>)(roots);
            auto ns=clock_ns()-begin;
            need(h==truth[ab&&second],"checksum");
            cout<<r<<','<<(ab?"AB":"AA")<<','<<j<<','<<(second?'B':'A')<<','<<ns<<','<<h<<'\n';
        }
    }
}
