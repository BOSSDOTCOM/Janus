#define NOMINMAX
#include <windows.h>
#include "experiment.h"
using namespace e7;
using Batch=vector<Game>;
using namespace std;
constexpr int treatments[]={Capture,Principal,Hash,Kills,Hist,Combo,CombinedSEE,Direct,Skip,Buy,Simple,Historical,Parity,Flip,Learn};
U cpu(){
    FILETIME a,b,k,u;need(GetThreadTimes(GetCurrentThread(),&a,&b,&k,&u)!=0,"accounting");
    return 100*((U(k.dwHighDateTime)<<32)+k.dwLowDateTime+(U(u.dwHighDateTime)<<32)+u.dwLowDateTime);
}
U cycles(){ULONG64 value;need(QueryThreadCycleTime(GetCurrentThread(),&value)!=0,"cycles");return value;}
U checksum(U h,const Report&r){
    return h*6364136223846793005ull+U(unsigned(r.answer.value))*65537+r.end.nodes*257+unsigned(head(r.answer))+r.bought;
}
__declspec(noinline) U sweep(const Batch& games,int p,const Model& model){
    NoEvents e;U h=0;
    for(auto&g:games)h=checksum(h,solve(g.path,4,0,p,model,e));
    return h;
}
struct Suite{
    string split;Batch games;Model model;U expected[PolicyCount]{};
    explicit Suite(string arm):split(arm),games(read(arm)){
        model.load("fit/policy.txt");
        for(auto&g:games){
            NoEvents obs;
            int goal=99999;
            for(int p:treatments){
                auto r=solve(g.path,4,0,p,model,obs,true);
                if(goal==99999)goal=r.answer.value;
                need(goal==r.answer.value,"value "+g.id);
                verify(g.path,r);
                expected[p]=checksum(expected[p],r);
            }
        }
        for(int p:treatments)need(expected[p]==sweep(games,p,model),"release mismatch");
    }
    void run(string kind,int round,int leg,string label,int p,int count){
        U digest=0;auto a=GetCurrentProcessorNumber();auto ct=cpu(),cc=cycles();
        auto t=clock_ns();
        for(int j=0;j<count;j++)digest+=sweep(games,p,model);
        auto ns=clock_ns()-t;
        cc=cycles()-cc;ct=cpu()-ct;auto b=GetCurrentProcessorNumber();
        need(a==4&&b==4&&digest==expected[p]*count,"migration or checksum");
        cout<<split<<','<<kind<<','<<round<<','<<leg<<','<<label<<','<<names[p]<<','<<count<<','<<ns<<','<<ct<<','<<cc<<','<<a<<','<<b<<','<<digest<<'\n';
    }
};
int main(int argc,char**argv)try{
    need(argc==3&&SetThreadAffinityMask(GetCurrentThread(),16),"args/affinity");
    LARGE_INTEGER freq;QueryPerformanceFrequency(&freq);
    auto t=clock_ns();initialize();auto init=clock_ns()-t;
    string mode=argv[1];int seed=stoi(argv[2]);mt19937 gen(seed);
    cerr<<"cpu4 QPC "<<freq.QuadPart<<" init "<<init<<" seed "<<seed<<"\n";
    cout<<"split,kind,block,leg,label,policy,reps,ns,cpu_ns,cycles,begin,end,digest\n";
    if(mode=="main"||mode=="pilot"){
        Suite s(mode=="pilot"?"dev":"test");
        int n=mode=="pilot"?4:24;
        vector<int> swap(n);iota(swap.begin(),swap.end(),0);shuffle(swap.begin(),swap.end(),gen);
        vector<int> alias=swap;shuffle(alias.begin(),alias.end(),gen);
        for(int r=-2;r<n;r++){
            int order=gen()%2;
            for(int k=0;k<2;k++){
                bool dup=bool(k^order);
                int flip=r<0?r+2:(dup?alias:swap)[r]%2;
                for(int j=0;j<4;j++){
                    bool b=bool(flip^int(j==1||j==2));
                    s.run(dup?"AA":"AB",r,j,b?"B":"A",b&&!dup?Learn:Skip,1);
                }
            }
        }
    }else if(mode=="grid"){
        for(string arm:{"test","natural","replica"}){
            Suite s(arm);vector<int> list(begin(treatments),end(treatments));
            for(int r=-1;r<4;r++){
                if(r<0||r%2==0)shuffle(list.begin(),list.end(),gen);
                else reverse(list.begin(),list.end());
                int j=0;
                for(int p:list)s.run("grid",r,j++,names[p],p,arm=="natural"?2:1);
            }
        }
    }else throw runtime_error("unknown timing mode");
    return 0;
}catch(exception&e){cerr<<e.what()<<'\n';return 1;}
