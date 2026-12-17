#define NOMINMAX
#include <windows.h>
#include <iostream>
#include <fstream>
#include <chrono>
#include <random>
#include <numeric>
#include "schedules.h"
using namespace lab;
using namespace std;
static void need(bool ok,string s){if(!ok)throw runtime_error(s);}
struct Record{int in,ply,a,b,ev,value,cut,state;};
struct Case{
    string split,group,id,task;
    Board board;
    int d,lo,hi;Result expected;
    vector<Record> rows;
    vector<Tape> replay;
};
vector<Case> cases;
using Batch=vector<Case*>;
const string tasks[]={"q2","q4","null"};
void inputs(){
    ifstream roots("corpus/roots.txt"),log("corpus/trace.txt");
    string sp,g,id,raw;
    while(getline(roots,sp,'|')){
        getline(roots,g,'|');getline(roots,id,'|');getline(roots,raw);
        Board b=core::parse(raw);need(core::fen(b)==raw,"fen "+id);
        for(auto task:tasks){
            Case c{sp,g,id,task,b,task=="q2"?2:4,task=="null"?-1:-32000,task=="null"?0:32000,{},{},{}};
            auto&r=c.expected;
            log>>r.score>>r.nodes>>r.cuts>>r.evals;
            need(r.nodes>0&&r.nodes<100000,"size");
            c.rows.resize(r.nodes);c.replay.resize(r.nodes);
            int path[5]={};Board boards[5];boards[0]=b;
            for(int i=0;i<r.nodes;i++){
                auto&x=c.rows[i];
                log>>x.in>>x.ply>>x.a>>x.b>>x.ev>>x.value>>x.cut>>x.state;
                need(bool(log)&&unsigned(x.ply)<=4,"trace");
                c.replay[i].state=x.state;
                if(int p=x.ply){
                    Move m[256];int n=core::generate(boards[p-1],m);
                    auto z=find_if(m,m+n,[&](Move u){return key(u)==x.in;});
                    need(z!=m+n,"illegal "+id);
                    c.replay[path[p-1]].moves.push_back(*z);
                    boards[p]=core::play(boards[p-1],*z);
                }
                path[x.ply]=i;
            }
            cases.push_back(std::move(c));
        }
    }
    string extra;need(cases.size()==720&&!(log>>extra),"corpus");
}
struct Stop{};
#ifdef MARK
struct Observer:Silent{
    const Case&c;
    int interrupt=-1,depth=-1;
    struct Frame{long long base,generated;int kids;} st[5]{};
    explicit Observer(const Case& C):c(C){}
    void enter(int i,int move,int ply,int a,int b){
        if(i==interrupt)throw Stop{};
        need(i<int(c.rows.size()),"too many nodes");
        auto x=c.rows[i];
        need(x.in==move&&x.ply==ply&&x.a==a&&x.b==b,"path "+c.id+" "+to_string(i));
        st[++depth]={ct.emit,0,0};
    }
    void leave(int i,int e,int v,int cut,int state){
        auto x=c.rows[i];
        need(x.state==state&&x.value==v&&x.cut==cut&&x.ev==e,"output "+c.id+" "+to_string(i));
        auto f=st[depth--];
        if(cut==1)ct.stand_moves+=ct.emit-f.base;
        if(cut==2){
            ct.cutfirst+=f.kids==1;
            ct.discarded+=max(0LL,f.generated-f.kids);
        }
    }
    void edge(Move){
        auto&f=st[depth];
        if(!f.kids)f.generated=ct.emit-f.base;
        f.kids++;ct.played++;ct.picks++;
    }
    void restored(const Board&b,Move m,const Board&z){need(core::play(b,m)==z,"restore");}
    void sorted(int n){ct.ordered+=n;}
    void scored(){ct.scoring++;}
    void wrote(int n){ct.writes+=n;}
    void terminalProbe(){ct.proofs++;}
};
void show(const Case& c,int m){
#define PRINT(k) <<','<<ct.k
    cout<<c.split<<','<<c.group<<','<<c.id<<','<<c.task<<','<<names[m]<<','<<c.expected.nodes
      <<','<<c.expected.score<<','<<c.expected.cuts<<','<<c.expected.evals
      PRINT(lists) PRINT(full) PRINT(witness) PRINT(witness_max) PRINT(witness_work) PRINT(geom) PRINT(king) PRINT(slides)
      PRINT(emit) PRINT(pseudo) PRINT(validate) PRINT(rejected) PRINT(scoring) PRINT(ordered) PRINT(picks) PRINT(played)
      PRINT(writes) PRINT(proofs) PRINT(probe) PRINT(success) PRINT(hits) PRINT(eval_calls) PRINT(stand_moves) PRINT(stages)
      PRINT(discarded) PRINT(cutfirst) PRINT(rechecks) PRINT(legal_validated)<<'\n';
}
template<int M> void verify(){
    for(auto& c:cases){
        tape=c.replay.data();auto old=c.board;
        Observer obs(c);ct={};
        auto r=run<Provider<M>>(c.board,c.d,c.lo,c.hi,obs);
        if constexpr(M==Reuse||M==Eager||M==First)ct.eval_calls=r.evals;
        need(r==c.expected&&c.board==old&&obs.depth==-1,"counts "+c.id+" "+c.task);
        show(c,M);
        if(r.nodes>1){
            Observer partial(c);partial.interrupt=r.nodes/2;
            try{run<Provider<M>>(c.board,c.d,c.lo,c.hi,partial);throw runtime_error("no interruption");}
            catch(Stop&){}
            need(old==c.board,"interrupted");
        }
    }
}
int main(int argc,char**)try{
    initialize();inputs();
    for(int k=0;k<64;k++)for(int i=0;i<2;i++){
        U king=1ull<<k,blocked=i?king<<8:king>>8;
        need(!((derived::safe[i][k]^conventional(k))&~blocked),"reachable guard mismatch");
    }
    cout<<"split,group,id,task,method,nodes,score,cuts,evals,lists,full,witness,witness_max,witness_work,geom,king,slides,emit,pseudo,validate,rejected,scoring,ordered,picks,played,writes,proofs,probe,success,hits,eval_calls,stand_moves,stages,discarded,cutfirst,rechecks,legal_validated\n";
    verify<Eager>();if(argc==1){
        verify<Reuse>();verify<Late>();verify<Hand>();verify<First>();verify<Auto>();verify<Cache>();
        verify<Select>();verify<Hybrid>();verify<Stage>();verify<Defer>();verify<Oracle>();verify<Prefix>();
    }
    return 0;
}catch(exception&e){cerr<<e.what()<<'\n';return 1;}
#else
using Clock=chrono::steady_clock;
long long now(){return chrono::duration_cast<chrono::nanoseconds>(Clock::now().time_since_epoch()).count();}
U cpu(){
    FILETIME a,b,k,u;
    if(!GetThreadTimes(GetCurrentThread(),&a,&b,&k,&u))throw runtime_error("cpu clock");
    return 100*((U(k.dwHighDateTime)<<32)+k.dwLowDateTime+(U(u.dwHighDateTime)<<32)+u.dwLowDateTime);
}
U cycles(){ULONG64 x;if(!QueryThreadCycleTime(GetCurrentThread(),&x))throw runtime_error("cycle");return x;}
U digest(Result r){return U(unsigned(r.score))*1000003+r.nodes*10007ull+r.evals*97ull+r.cuts;}
template<int M> __declspec(noinline) U sweep(const Batch& jobs,bool test){
    U h=0;Silent silent;
    for(auto ptr:jobs){
        const Case& c=*ptr;
        if constexpr(M==Oracle||M==Prefix)tape=c.replay.data();
        auto r=run<Provider<M>>(c.board,c.d,c.lo,c.hi,silent);
        if(test)need(r==c.expected,"release "+c.id+" "+names[M]);
        h=h*0x9e3779b185ebca87ull+digest(r);
    }
    return h;
}
using Fn=U(*)(const Batch&,bool);
#ifdef REVERSE
Fn reversed[]={sweep<Prefix>,sweep<Oracle>,sweep<Defer>,sweep<Stage>,sweep<Hybrid>,sweep<Select>,sweep<Cache>,sweep<Auto>,sweep<First>,sweep<Hand>,sweep<Late>,sweep<Reuse>,sweep<Eager>};
Fn method(int m){return reversed[12-(m==Dup?0:m)];}
#else
Fn normal[]={sweep<Eager>,sweep<Reuse>,sweep<Late>,sweep<Hand>,sweep<First>,sweep<Auto>,sweep<Cache>,sweep<Select>,sweep<Hybrid>,sweep<Stage>,sweep<Defer>,sweep<Oracle>,sweep<Prefix>};
Fn method(int m){return normal[m==Dup?0:m];}
#endif
void measure(const Batch& group,string label,int idx,int slot,int m,int reps,int nodes,U expected){
    auto fn=method(m);
    U total=0,used=cpu(),ticks=cycles();
    auto t=now();
    for(int i=0;i<reps;i++)total+=fn(group,false);
    auto ns=now()-t;
    ticks=cycles()-ticks;used=cpu()-used;
    need(total==expected*reps,"digest");
    cout<<label<<','<<group[0]->task<<','<<idx<<','<<slot<<','<<names[m]<<','<<reps<<','<<nodes<<','<<ns<<','<<used<<','<<ticks<<','<<total<<'\n';
}
int main(int argc,char**argv)try{
    need(SetThreadAffinityMask(GetCurrentThread(),16)!=0,"affinity");
    LARGE_INTEGER f;QueryPerformanceFrequency(&f);
    auto start=now();initialize();auto ns=now()-start;
    cerr<<"cpu 4 qpc "<<f.QuadPart<<" setup ns "<<ns<<" Board "<<sizeof(Board)<<" Move "<<sizeof(Move)<<"\n";
    inputs();
    int layout=0;
#ifdef REVERSE
    layout=1;
#endif
    string mode=argc>1?argv[1]:"verify";
    mt19937 rng(61301+layout);
    cout<<"split,task,block,slot,method,reps,nodes,ns,cpu_ns,cycles,digest\n";
    for(string sp:{"dev","test","natural","stress"})for(string task:tasks){
        if(mode=="collect"&&(sp!="test"||task!="q4"))continue;
        Batch jobs;int nodes=0;
        for(auto&c:cases)if(c.split==sp&&c.task==task){jobs.push_back(&c);nodes+=c.expected.nodes;}
        U expected=method(0)(jobs,true);
        for(int m=0;m<Total;m++)need(method(m)(jobs,true)==expected,"check");
        if(mode=="verify")continue;
        vector<int> pool;
        if(mode=="screen")pool={Eager,Reuse,Oracle,Prefix};
        else for(int i=0;i<Total;i++)pool.push_back(i);
        int n=int(pool.size()),reps=(256000+nodes-1)/nodes;
        if(mode=="roots"){
            if(sp!="test"||task!="q4")continue;
            for(auto c:jobs){
                Batch one={c};
                for(int b=-2;b<9;b++){
                    shuffle(pool.begin(),pool.end(),rng);
                    for(int i=0;i<n;i++)measure(one,c->id,b,i,pool[i],128,c->expected.nodes,digest(c->expected));
                }
            }
            continue;
        }
        int block=-2;
        for(int pass=-1;pass<2;pass++){
            vector<int> offsets(n);iota(offsets.begin(),offsets.end(),0);
            shuffle(pool.begin(),pool.end(),rng);shuffle(offsets.begin(),offsets.end(),rng);
            for(int j=0;j<(pass<0?2:n);j++,block++){
                for(int i=0;i<n;i++){
                    int z=(offsets[j]+(i%2?(i+1)/2:n-i/2))%n;
                    measure(jobs,sp,block,i,pool[z],reps,nodes,expected);
                }
            }
        }
    }
    cerr<<"validated "<<mode<<" layout "<<layout<<'\n';return 0;
}catch(exception&e){cerr<<e.what()<<'\n';return 1;}
#endif
