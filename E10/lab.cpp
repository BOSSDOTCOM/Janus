#define NOMINMAX
#include <windows.h>
#include <psapi.h>
#include "games.h"
using namespace e8;
int head(const Answer& a){return a.line.length?a.line.moves[0]:-1;}
mem::Result run(const Path& g,int d,int e,int m,int n,int a){
    if(m==99){need(n==1024&&e!=2&&!a,"reference");
        auto z=proof::solve(g,d,1,e);return {z.answer,z.visits,{}};}
    return mem::solve(g,d,1,e,m,n,a);
}
U cpu(){
    FILETIME a,b,c,d;need(GetThreadTimes(GetCurrentThread(),&a,&b,&c,&d),"cpu");
    return 100*((U(c.dwHighDateTime)<<32)+c.dwLowDateTime+(U(d.dwHighDateTime)<<32)+d.dwLowDateTime);
}
struct Spec{int id,n;};
int main(int argc,char**argv)try{
    need(argc==10,"task arm count d ev arch id:n,... seed batch");
    string task=argv[1],arm=argv[2];int n=stoi(argv[3]),d=stoi(argv[4]),ev=stoi(argv[5]),arch=stoi(argv[6]);
    mt19937 rng(stoi(argv[8]));int size=stoi(argv[9]);
    istringstream words(argv[7]);string w;vector<Spec> ms;
    while(getline(words,w,',')){auto pos=w.find(':');ms.push_back({stoi(w),pos==string::npos?1024:stoi(w.substr(pos+1))});}
    auto st=clock_ns();initialize();auto init=clock_ns()-st;
    auto games=read(arm);need(n<=int(games.size())&&n%size==0,"partition");
    int chunks=n/size;
    vector<int> seq(n);iota(seq.begin(),seq.end(),0);
    if(task=="stat"){
        cout<<"game,d,ev,q,arch,m,slots,value,key,n,pv,reads,match,used,stores,joins,evict,reject,older,both,merged,cross,evals,moves,hints,strong,unused,once,many,touched,scan,ns\n";
        for(int j=0;j<n;j++){
            auto& g=games[j];int value=999999;
            for(auto [m,s]:ms){
                auto start=clock_ns();auto r=run(g.path,d,ev,m,s,arch);auto ns=clock_ns()-start;
                auto& a=r.answer;auto c=r.c;
                if(value==999999)value=a.value;
                need(value==a.value,"mismatch "+g.id+" "+to_string(m));
                need(c.stores==c.untouched+c.once+c.many,"birth");
                cout<<g.id<<','<<d<<','<<ev<<",1,"<<arch<<','<<m<<','<<s<<','<<a.value<<','<<head(a)<<','<<r.visits<<',';
                for(int i=0;i<a.line.length;i++)cout<<a.line.moves[i]<<'.';
                for(U x:{c.reads,c.match,c.used,c.stores,c.joins,c.evict,c.reject,c.older,c.both,c.merged,c.cross,c.ev,c.moves,c.hints,c.hitMore,c.untouched,c.once,c.many,c.touched,c.scan})cout<<','<<x;
                cout<<','<<ns<<'\n';
            }
        }
    }else{
        need(SetThreadAffinityMask(GetCurrentThread(),16),"affinity");
        shuffle(seq.begin(),seq.end(),rng);
        cout<<"arm,d,ev,arch,round,block,kind,leg,label,m,slots,game,ns,n,value,key,reps,batch,cpu,cycles\n";
        struct Sample{long long ns;U visits;int score,key;};
        auto leg=[&](int pass,int block,string kind,int order,char label,Spec x,int reps){
            Sample out[256];
            need(size<=256&&4==GetCurrentProcessorNumber(),"cpu");
            ULONG64 cycles=0,end=0;
            U ct=cpu();QueryThreadCycleTime(GetCurrentThread(),&cycles);auto start=clock_ns();
            for(int j=0;j<size;j++){
                auto& g=games[seq[block*size+j]];
                auto begin=clock_ns();U count=0;int score=0,k=0;
                for(int u=0;u<reps;u++){
                    auto z=run(g.path,d,ev,x.id,x.n,arch);
                    score+=z.answer.value;count+=z.visits;k+=head(z.answer);
                }
                out[j]={clock_ns()-begin,count,score,k};
            }
            auto ns=clock_ns()-start;QueryThreadCycleTime(GetCurrentThread(),&end);ct=cpu()-ct;
            need(4==GetCurrentProcessorNumber(),"cpu");
            for(int j=0;j<size;j++){
                auto& a=out[j];
                cout<<arm<<','<<d<<','<<ev<<','<<arch<<','<<pass<<','<<block<<','<<kind<<','<<order<<','<<label<<','<<x.id<<','<<x.n<<','<<games[seq[block*size+j]].id<<','<<a.ns<<','<<a.visits<<','<<a.score<<','<<a.key<<','<<reps<<','<<ns<<','<<ct<<','<<end-cycles<<'\n';
            }
        };
        for(auto m:ms)leg(-1,0,"warm",0,'A',m,1);
        if(task=="grid"){
            shuffle(ms.begin(),ms.end(),rng);
            for(int r=0;r<2;r++){
                for(int b=0;b<chunks;b++){int j=0;for(auto m:ms)leg(r,b,"grid",j++,'A',m,1);}
                reverse(ms.begin(),ms.end());
            }
        }else{
            bool cal=task=="cal";
            need(ms.size()==2&&chunks%2==0,"pair");
            vector<int> block(chunks);iota(block.begin(),block.end(),0);
            for(int r=0;r<(cal?1:2);r++){
                shuffle(block.begin(),block.end(),rng);
                vector<int> aa=block,ab=block;
                shuffle(aa.begin(),aa.end(),rng);shuffle(ab.begin(),ab.end(),rng);
                for(int b:block){
                    int first=rng()%2;
                    for(int x=0;x<2;x++){
                        bool dup=bool(x^first);if(r&&dup)continue;
                        for(int j=0;j<4;j++){
                            bool second=bool((dup?aa:ab)[b]%2)^bool(j==1||j==2);
                            leg(r,b,dup?"AA":cal?"dose":"AB",j,second?'B':'A',ms[second&&!dup],cal?20+(second&&!dup):1);
                        }
                    }
                }
            }
        }
    }
    PROCESS_MEMORY_COUNTERS pc{};
    GetProcessMemoryInfo(GetCurrentProcess(),&pc,sizeof(pc));
    cerr<<"globalInitNs "<<init<<" peakWorkingSet "<<pc.PeakWorkingSetSize<<"\n";
}catch(exception& e){cerr<<e.what()<<'\n';return 1;}
