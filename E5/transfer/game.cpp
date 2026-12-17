#define NOMINMAX
#include <windows.h>
#include <random>
#include "../traverse.h"
struct Game {vector<Root> seq;int work=0;U digest=0;};
Game gs[8];
template<int M,bool V> __declspec(noinline) U run(Game&g){
    U h=0;Work w{};
    for(auto&r:g.seq){
        Board old=r.b;
        h=h*0x31874361ull+runone<M,V>(r,0,w);
        if constexpr(V)assert(old==r.b);
    }
    if constexpr(V)assert(w.nodes==g.work);
    return h;
}
int main(int argc,char**argv){
    assert(argc==2&&SetThreadAffinityMask(GetCurrentThread(),1));
    prepare();
    U conventional[2][64]={};
    U t=tick();
    for(int f=0;f<2;f++)for(int s=0;s<64;s++){
        U r=core::relevant(f,s);
        while(r)conventional[f][take(r)]|=1ull<<s;
    }
    cerr<<"transpose ns "<<tick()-t<<"\n";
    assert(memcmp(conventional,dependency,sizeof(conventional))==0);
    ifstream f("sequence.txt");
    int id,n;string p;
    while(f>>id>>n&&getline(f,p)){
        Root r{};
        r.b=core::parse(p.substr(1));gs[id].seq.push_back(std::move(r));gs[id].work+=n;
    }
    using F=U(*)(Game&);
    F kernel[]={run<Full,false>,run<Byte,false>,run<Expert,false>,run<Static,false>,run<Ctx,false>,run<Full,false>};
    bool check=string(argv[1])=="check";
    if(check)loadrefs();
    for(auto&g:gs){
        assert(g.work>0);g.digest=kernel[0](g);
        if(check){
            F verify[]={run<Full,true>,run<Byte,true>,run<Expert,true>,run<Static,true>,run<Ctx,true>};
            for(auto fn:verify)assert(fn(g)==g.digest);
        }
        for(auto fn:kernel)assert(fn(g)==g.digest);
        cerr<<"game "<<g.seq.size()<<' '<<g.work<<" verified "<<g.digest<<"\n";
    }
    if(check)return 0;
    mt19937 rng(51005);
    puts("game,roots,nodes,trial,order,method,reps,ns,digest");
    for(int i=0;i<8;i++){
        auto &g=gs[i];int reps=(24000+g.work-1)/g.work;
        int ids[]={0,1,2,3,4,5};shuffle(begin(ids),end(ids),rng);
        int offsets[18];iota(offsets,offsets+18,0);shuffle(offsets,offsets+18,rng);
        for(int j=-2;j<18;j++)for(int k=0;k<6;k++){
            constexpr int sequence[]={0,1,5,2,4,3}; // every directed adjacency occurs once per design
            int m=ids[(sequence[k]+(j<0?-j:offsets[j]))%6];U sum=0;
            auto fn=kernel[m];
            U start=tick();
            for(int rep=0;rep<reps;rep++){asm volatile("":::"memory");sum+=fn(g);}
            U ns=tick()-start;
            assert(sum==g.digest*reps);
            printf("%d,%zu,%d,%d,%d,%s,%d,%llu,%llu\n",i,g.seq.size(),g.work,j,k,m==5?"duplicate":names[m],reps,ns,sum);
        }
    }
}
