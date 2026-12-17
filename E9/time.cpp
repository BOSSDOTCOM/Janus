#define NOMINMAX
#include <windows.h>
#include "run.h"
#include "../out/e9/compact.h"
using namespace e8;
U cpu(){
    FILETIME a,b,c,d;need(GetThreadTimes(GetCurrentThread(),&a,&b,&c,&d),"cpu");
    return 100*((U(c.dwHighDateTime)<<32)+c.dwLowDateTime+(U(d.dwHighDateTime)<<32)+d.dwLowDateTime);
}
U cycles(){ULONG64 c;need(QueryThreadCycleTime(GetCurrentThread(),&c),"cycles");return c;}
struct Sample{long long ns;U visits;int score,key;};
int main(int argc,char**argv)try{
    need(argc==10&&SetThreadAffinityMask(GetCurrentThread(),16),"kind arm n d eval scout list seed size");
    string task=argv[1],arm=argv[2];int n=stoi(argv[3]),d=stoi(argv[4]),ev=stoi(argv[5]),pvs=stoi(argv[6]);
    auto ms=methods(argv[7]);mt19937 rng(stoi(argv[8]));int size=stoi(argv[9]);
    LARGE_INTEGER hz;QueryPerformanceFrequency(&hz);
    auto t=clock_ns();initialize();
    cerr<<"init "<<clock_ns()-t<<" qpc "<<hz.QuadPart<<" Search "<<sizeof(Search)<<" Board "<<sizeof(Board)<<" Ranked "<<sizeof(Ranked)<<'\n';
    auto games=read(arm);
    need(n<=int(games.size())&&n%size==0,"partition");
    vector<janus::compact::Path> base(n);
    for(int i=0;i<n;i++)for(auto& x:games[i].path)base[i].push_back({x.b,x.hash});
    int chunks=n/size;
    vector<int> seq(n);iota(seq.begin(),seq.end(),0);
    shuffle(seq.begin(),seq.end(),rng);
    cout<<"arm,d,ev,pvs,round,block,kind,leg,label,method,game,ns,n,value,key,reps,batch,cpu,cycles\n";
    auto leg=[&](int pass,int block,string kind,int order,char label,int m,int reps){
        Sample out[256];
        need(size<=256&&4==GetCurrentProcessorNumber(),"size or CPU");
        NoEvents quiet;
        U ct=cpu(),cc=cycles();auto start=clock_ns();
        for(int j=0;j<size;j++){
            auto& g=games[seq[block*size+j]];
            auto begin=clock_ns();
            U count=0;int score=0,k=0;
            for(int u=0;u<reps;u++){
                if(m==200){
                    janus::compact::Search job(base[seq[block*size+j]]);
                    for(int t=1;t<=d-2;t++)job.search(t);
                    auto z=job.search(d);
                    score+=z.value;count+=job.stats.nodes;k+=z.line.length?z.line.moves[0]:-1;
                    continue;
                }
                auto result=run(g,d,m,ev,pvs,quiet);
                score+=result.a.value;count+=result.t.nodes;k+=head(result.a);
            }
            out[j]={clock_ns()-begin,count,score,k};
        }
        auto ns=clock_ns()-start;cc=cycles()-cc;ct=cpu()-ct;
        need(4==GetCurrentProcessorNumber(),"cpu");
        for(int j=0;j<size;j++){
            auto& a=out[j];
            cout<<arm<<','<<d<<','<<ev<<','<<pvs<<','<<pass<<','<<block<<','<<kind<<','<<order<<','<<label<<','<<m<<','<<games[seq[block*size+j]].id<<','<<a.ns<<','<<a.visits<<','<<a.score<<','<<a.key<<','<<reps<<','<<ns<<','<<ct<<','<<cc<<'\n';
        }
    };
    for(int m:ms)leg(-1,0,"warm",0,'A',m,1);
    if(task=="grid"){
        shuffle(ms.begin(),ms.end(),rng);
        for(int r=0;r<2;r++){
            for(int b=0;b<chunks;b++){
                int j=0;for(int m:ms)leg(r,b,"grid",j++,'A',m,1);
            }
            reverse(ms.begin(),ms.end());
        }
    }else{
        bool cal=task=="cal";
        need(ms.size()==2&&chunks%2==0,"two methods");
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
}catch(exception&e){cerr<<e.what()<<'\n';return 1;}
