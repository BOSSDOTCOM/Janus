#define NOMINMAX
#include <windows.h>
#include "../../engine/tactical.h"
#include <iostream>
#include <fstream>
#include <vector>
#include <numeric>
#include <algorithm>
#include <array>
#include <random>
#include <cmath>
#include <stdexcept>
using namespace std;
using namespace janus;
struct Other : Silent {};
struct Root { Board b; Result answer[2]; };
vector<Root> roots;
void insist(bool ok,const char* why){if(!ok)throw runtime_error(why);}
U reduce(U hash,const Result& result){
    return (hash*0x2545f4914f6cdd1dULL)^U(result.score)^(U(result.nodes)<<17)^(U(result.cuts)<<32)^(U(result.evals)<<46);
}
using Fn=U(*)(int,int);
template<class O> __attribute__((noinline)) U measure(int profile,int sweeps){
    U total=0;
    for(int i=0;i<sweeps;i++){
        asm volatile("":::"memory");
        U sum=0;
        for(const auto& r:roots){
            O obs;
            auto answer=run<Legal>(r.b,4,profile?-1:-32000,profile?0:32000,obs);
            sum=reduce(sum,answer);
        }
        total+=sum;
    }
    return total;
}
Fn funcs[2]={measure<Silent>,measure<Other>};
U digest[2]{},nodes[2]{};
void load(){
    initialize();
    ifstream source("../../E6/corpus/roots.txt"),trace("../../E6/corpus/trace.txt");
    string line;
    while(getline(source,line)){
        Root r{};
        for(int task=0;task<3;task++){
            Result answer;
            trace>>answer.score>>answer.nodes>>answer.cuts>>answer.evals;
            insist(bool(trace) && answer.nodes>0,"oracle");
            if(task>0)r.answer[task-1]=answer;
            string ignored;
            getline(trace,ignored);
            for(int n=0;n<answer.nodes;n++)getline(trace,ignored);
        }
        if(!line.starts_with("dev|"))continue;
        r.b=core::parse(line.substr(line.rfind('|')+1));
        for(int p=0;p<2;p++){
            Other obs;
            auto a=tactical(r.b,4,p?-1:-32000,p?0:32000);
            auto b=run<Legal>(r.b,4,p?-1:-32000,p?0:32000,obs);
            insist(a==r.answer[p] && a==b,"oracle disagreement");
            digest[p]=reduce(digest[p],a);
            nodes[p]+=a.nodes;
        }
        roots.push_back(r);
    }
    insist(roots.size()==96 && funcs[0]!=funcs[1],"roots or clone");
    cerr<<"addresses "<<hex<<uintptr_t(funcs[0])<<" "<<uintptr_t(funcs[1])<<dec<<" nodes "<<nodes[0]<<" "<<nodes[1]<<'\n';
}
void topology(){
    DWORD bytes=0;
    GetLogicalProcessorInformationEx(RelationAll,nullptr,&bytes);
    vector<unsigned char> v(bytes);
    insist(bytes && GetLogicalProcessorInformationEx(RelationAll,(PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)v.data(),&bytes),"topology");
    for(unsigned i=0;i<bytes;){
        auto p=(PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)(v.data()+i);
        if(p->Relationship==RelationProcessorCore || p->Relationship==RelationProcessorPackage){
            cerr<<(p->Relationship==RelationProcessorCore?"core ":"package ")<<"group "<<p->Processor.GroupMask[0].Group<<" mask "<<hex<<p->Processor.GroupMask[0].Mask<<dec<<" flags "<<int(p->Processor.Flags)<<'\n';
        }
        if(p->Relationship==RelationCache)
            cerr<<"cache L"<<int(p->Cache.Level)<<" type "<<int(p->Cache.Type)<<" bytes "<<p->Cache.CacheSize<<" line "<<p->Cache.LineSize<<" mask "<<hex<<p->Cache.GroupMask.Mask<<dec<<'\n';
        if(p->Relationship==RelationNumaNode)cerr<<"NUMA "<<p->NumaNode.NodeNumber<<" mask "<<hex<<p->NumaNode.GroupMask.Mask<<dec<<'\n';
        insist(p->Size>0,"topology record");
        i+=p->Size;
    }
}
U cpu(){
    FILETIME c,e,k,u;
    insist(GetThreadTimes(GetCurrentThread(),&c,&e,&k,&u),"cpu");
    auto ticks=[](FILETIME t){return (U(t.dwHighDateTime)<<32)|t.dwLowDateTime;};
    return ticks(k)+ticks(u);
}
U cycles(){ULONG64 value;insist(QueryThreadCycleTime(GetCurrentThread(),&value),"cycles");return value;}
U clockTicks(){LARGE_INTEGER v;insist(QueryPerformanceCounter(&v),"qpc");return v.QuadPart;}
U freq;
struct Row{
    int period,block,seq,p,d,leg,b,sweeps,fn;
    U start,ticks,cpu100,cycle,digest;
};
vector<Row> rows;
U leg(int period,int block,int seq,int p,int d,int i,int b,int reps,int fn){
    Fn f=funcs[fn];
    insist(GetCurrentProcessorNumber()==4,"migration");
    U c=cpu(),q=cycles(),t=clockTicks();
    U got=f(p,reps);
    asm volatile(""::"r"(got):"memory");
    U dt=clockTicks()-t,dq=cycles()-q,dc=cpu()-c;
    insist(dt && got==digest[p]*reps && GetCurrentProcessorNumber()==4,"clock, digest or migration");
    rows.push_back({period,block,seq,p,d,i,b,reps,fn,t,dt,dc,dq,got});
    return dt;
}
int main(int argc,char** argv)try{
    insist(argc==2,"period");
    int period=stoi(argv[1]);
    topology();
    insist(SetThreadAffinityMask(GetCurrentThread(),16)!=0,"pin");
    LARGE_INTEGER f;insist(QueryPerformanceFrequency(&f),"freq");freq=f.QuadPart;
    cerr<<"QPC "<<freq<<" cpu "<<GetCurrentProcessorNumber()<<" priority "<<GetPriorityClass(GetCurrentProcess())<<'\n';
    load();if(period<0)return 0;
    rows.reserve(400);
    int reps[2];
    for(int p=0;p<2;p++){
        for(int j=0;j<2;j++)leg(period,-3+j,-1,p,0,0,j,100,j);
        U pilot=leg(period,-1,-1,p,0,0,0,100,0);
        reps[p]=100*max(1,int(round(double(freq)*0.020/pilot)));
        cerr<<"profile "<<p<<" pilot "<<pilot<<" reps "<<reps[p]<<'\n';
    }
    mt19937 rng(79019+period*59+LAYOUT);
    int levels[]={0,1,3,5,10,-1};
    array<array<int,8>,12> order;
    for(auto& a:order){a={0,0,0,0,1,1,1,1};shuffle(a.begin(),a.end(),rng);}
    array<int,12> cells;iota(cells.begin(),cells.end(),0);
    for(int block=0;block<8;block++){
        shuffle(cells.begin(),cells.end(),rng);
        int seq=0;
        for(int cell:cells){
            int p=cell/6,d=levels[cell%6],first=order[cell][block];
            for(int i=0;i<4;i++){
                int b=first^(i==1||i==2);
                int n=reps[p]+b*max(0,d)*(reps[p]/100);
                leg(period,block,seq,p,d,i,b,n,b && d==-1);
            }
            seq++;
        }
    }
    cout<<"layout,period,block,seq,profile,dose,leg,b,sweeps,fn,start,ticks,hz,cpu100,cycles,digest\n";
    for(auto& x:rows)cout<<LAYOUT<<','<<x.period<<','<<x.block<<','<<x.seq<<','<<x.p<<','<<x.d<<','<<x.leg<<','<<x.b<<','<<x.sweeps<<','<<x.fn<<','<<x.start<<','<<x.ticks<<','<<freq<<','<<x.cpu100<<','<<x.cycle<<','<<x.digest<<'\n';
    return 0;
}catch(exception& e){cerr<<e.what()<<'\n';return 1;}
