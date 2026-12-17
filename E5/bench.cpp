#define NOMINMAX
#include <windows.h>
#include <random>
#include "traverse.h"
using Fn=U(*)(Root&,int,Work&);
template<bool V,size_t...I> auto table(index_sequence<I...>){return array<Fn,Num>{runone<I,V>...};}
const auto fast=table<false>(make_index_sequence<Num>());
const auto audit=table<true>(make_index_sequence<Num>());
const char* tasks[]={"all","partial","q2","q4","null","fusion"};
constexpr int Duplicate=Num,Offline=Num+1,Init=Num+2,Periodic=Num+3,Classify=Num+4;
const char* label(int m){
    if(m<Num)return names[m];
    return array{"duplicate","offline","init","periodic","classify"}[m-Num];
}
vector<Root> roots;
struct Batch{string split,group;int task;vector<Root*> rows;int nodes=0,caps=0,asked=0,none=0,checks=0;U digest=0;int empirical=-1;};
vector<Batch> batchList;
array<int,6> policy,first;
vector<int> methods(int task){
    vector<int> choices;
    for(int m=task==5?Separate:Full;m<(task==5?Num:Separate);m++)choices.push_back(m);
    return choices;
}
void inputs(){
    ifstream in("roots.txt"),q("qexpected.txt");
    string line;
    while(getline(in,line)){
        istringstream ss(line);Root r{};string fen;
        getline(ss,r.split,'|');getline(ss,r.group,'|');getline(ss,r.id,'|');getline(ss,fen);
        r.b=core::parse(fen);
        for(auto&e:r.expected)q>>e.score>>e.nodes>>e.cut>>e.eval;
        assert(!q.fail());roots.push_back(std::move(r));
    }
    assert(roots.size()==228);
}
__declspec(noinline) U loop(const Batch&b,int m,int n){
    int t=b.task;
    if(m==Offline)m=policy[t];
    if(m==Init)m=first[t];
    if(m==Periodic)m=b.empirical;
    if(m==Duplicate)m=t==5?HandFuse:Full;
    auto fn=fast[m==Classify?0:m];
    Work scratch{};U h=0;
    for(int i=0;i<n;i++){
        Root&r=*b.rows[i];auto f=fn;
        if(m==Classify){
            auto&x=r.b;
            int density=popcount(x.bb[0][2]|x.bb[1][2]|x.bb[0][3]|x.bb[1][3]|x.bb[0][4]|x.bb[1][4]);
            f=fast[t==5?(density>=8?AutoFuse:HandFuse):(density>=8?Byte:Full)];
        }
        h=h*0x100000001b3ull+f(r,t,scratch);
    }
    return h;
}
void batches(bool checking){
    if(checking)loadrefs();
    if(checking)puts("split,stratum,id,task,nodes,captures,asked,noCaptureRoots,promos,castles,ep,stationary,digest");
    for(int t=0;t<6;t++)for(auto&r:roots){
        if(batchList.empty()||batchList.back().split!=r.split||batchList.back().group!=r.group||t!=batchList.back().task)
            batchList.push_back({r.split,r.group,t,{}});
        auto& b=batchList.back();b.rows.push_back(&r);
        Board before=r.b;
        Work work{};
        int base=t==5?HandFuse:Full;
        if(checking){
            U expected=audit[base](r,t,work);
            for(int m:methods(t)){
                Work tmp{};
                if(m!=base){
                    U x=audit[m](r,t,tmp);
                    require((m==Blank&&t<2)||x==expected,"audited checksum "+r.id+names[m]);
                }
                U y=fast[m](r,t,tmp);
                require((m==Blank&&t<2)||y==expected,"release checksum "+r.id+names[m]);
                require(r.b==before,"parent lost "+r.id);
            }
            if(t>=2&&t<=4){work.nodes=r.expected[t-2].nodes;work.asked=r.expected[t-2].eval;}
            printf("%s,%s,%s,%s,%d,%d,%d,%d,%d,%d,%d,%d,%llu\n",r.split.c_str(),r.group.c_str(),r.id.c_str(),tasks[t],
                   work.nodes,work.captures,work.asked,work.none,work.promos,work.castle,work.ep,work.stationary,expected);
        }else{
            if(t>=2&&t<=4){
                // Prepared later from the saved verification-only tape.
                work.nodes=r.expected[t-2].nodes;
            }else{
                Move a[256],z[256];int n=generate(r.b,a),p=99999,q=99999;
                for(int j=0;j<n;j++){int v=key(a[j]);if(v<p){q=p;p=v;}else q=min(q,v);}
                work.nodes=n+1;
                for(int j=0;j<n;j++)if(key(a[j])<=q)work.nodes+=generate(play(r.b,a[j]),z);
            }
        }
        b.nodes+=work.nodes;b.caps+=work.captures;b.asked+=work.asked;b.none+=work.none;
    }
    if(checking){
        ofstream o("oracle.tape");
        for(auto&r:roots)for(auto&t:r.tape){o<<t.size();for(auto a:t)o<<' '<<a;o<<'\n';}
        cerr<<"verified "<<roots.size()<<" roots all tasks PASS\n";
    }else{
        ifstream input("oracle.tape");
        for(auto&r:roots)for(auto&t:r.tape){int n;input>>n;assert(input&&n>=0);t.resize(n);for(auto&y:t)input>>y;}
        assert(!input.fail());
        for(auto&b:batchList)b.digest=loop(b,b.task==5?HandFuse:Full,b.rows.size());
    }
}
U prefixAnswer;
U sample(const Batch&b,int m,int reps,int n,U&each){
    U start=tick(),v=0;
    for(int x=0;x<reps;x++){
        asm volatile("" ::: "memory");
        v+=loop(b,m,n);
    }
    U ns=tick()-start;
    each=v/reps;
    // Unsigned modular checksum can wrap on repeated calls.
    int t=b.task;
    if(!(m==Blank&&t<2)){
        U target=(n==int(b.rows.size())?b.digest:prefixAnswer)*reps;
        require(v==target,"timing digest mismatch");
    }
    each=v;
    return ns;
}
int main(int argc,char**argv){
    assert(argc==2);
    string phase=argv[1];bool checking=phase=="check",screen=phase=="screen",dev=phase=="dev";
    assert(checking||screen||dev||phase=="test");
    DWORD_PTR mask,systemmask;assert(GetProcessAffinityMask(GetCurrentProcess(),&mask,&systemmask));
    assert(SetThreadAffinityMask(GetCurrentThread(),mask&-mask));
    LARGE_INTEGER freq;QueryPerformanceFrequency(&freq);
    cerr<<"cpu "<<GetCurrentProcessorNumber()<<" QPC "<<freq.QuadPart<<" Board "<<sizeof(Board)<<" Move "<<sizeof(Move)
        <<" Memo "<<sizeof(Memo)<<" Rays "<<sizeof(Rays)<<'\n';
    prepare();inputs();batches(checking);
    if(checking)return 0;
    if(!dev&&!screen){
        ifstream file("policy.txt");
        for(int t=0;t<6;t++){file>>policy[t];assert(file&&policy[t]>=0&&policy[t]<Num&&policy[t]!=Blank);}
    }
    mt19937 rng(screen?190011:dev?123400:477177);
    puts("split,stratum,task,kind,block,order,method,choice,roots,nodes,reps,ns,digest");
    first.fill(-1);
    for(auto&b:batchList){
        const int t=b.task;
        if((dev||screen)?b.split!="dev":b.split=="dev"||b.split=="fixture")continue;
        if(screen&&t!=0)continue;
        auto candidates=methods(t);
        auto print=[&](const char*kind,int block,int ord,int method,int reps,int n){
            U digest;U ns=sample(b,method,reps,n,digest);
            int id=method==Offline?policy[t]:method==Init?first[t]:method==Periodic?b.empirical:method;
            printf("%s,%s,%s,%s,%d,%d,%s,%s,%d,%d,%d,%llu,%llu\n",b.split.c_str(),b.group.c_str(),tasks[t],
                kind,block,ord,label(method),label(id),n,n==int(b.rows.size())?b.nodes:0,reps,ns,digest);
            return ns;
        };
        if(screen)candidates={Full,Blank};
        if(!dev&&!screen){
            // Pilot on a prefix. Every pilot execution, including the warmup, is billed separately.
            prefixAnswer=loop(b,t==5?HandFuse:Full,2);
            auto pilot=candidates;
            erase(pilot,int(Blank));
            U scores[Num][3]{};
            for(int a=-1;a<3;a++){
                shuffle(pilot.begin(),pilot.end(),rng);int p=0;
                for(int m:pilot){
                    U v=print("pilot",a,p++,m,16,2);
                    if(a>=0)scores[m][a]=v;
                }
            }
            U start=tick();
            for(int m:pilot){
                auto*s=scores[m];sort(s,s+3);
                if(b.empirical<0||s[1]<scores[b.empirical][1])b.empirical=m;
            }
            if(first[t]<0)first[t]=b.empirical;
            U elapsed=tick()-start;
            cerr<<"decide "<<b.split<<' '<<b.group<<' '<<tasks[t]<<' '<<label(b.empirical)<<' '<<elapsed<<'\n';
        }
        candidates.push_back(Duplicate);
        if(!screen&&!dev)for(int m=Offline;m<=Classify;m++)candidates.push_back(m);
        shuffle(candidates.begin(),candidates.end(),rng);
        int len=candidates.size();
        int count=screen?12:len<12?len*2:len;
        int target=screen?6000:dev?6000:12000;
        int reps=max(1,(target+b.nodes-1)/b.nodes);
        vector<int> rotations(count);iota(rotations.begin(),rotations.end(),0);
        shuffle(rotations.begin(),rotations.end(),rng);
        for(int block=-2;block<count;block++){
            int start=block<0?-block:rotations[block];
            for(int i=0;i<len;i++)print("run",block,i,candidates[(start+i)%len],reps,b.rows.size());
        }
        fflush(stdout);
    }
}

