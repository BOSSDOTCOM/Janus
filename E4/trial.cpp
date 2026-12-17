#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <cassert>
#include <algorithm>
#include <random>
#include <vector>
#include <array>
#include <chrono>
#include <string>
#include <numeric>
#include "methods.h"
using namespace std;
using Clock=chrono::steady_clock;
W nanos(){return chrono::duration_cast<chrono::nanoseconds>(Clock::now().time_since_epoch()).count();}
struct Expected{State before,after;U j,e;bool ok;};
struct Job {
    int id,k,mode,mix,N,L;
    vector<State> roots;
    vector<Action> act;
    vector<Expected> ref;
    W result=0;
};
const char* mixname[]={"balanced","quiet","local","broad","cluster"};
const char* modeName="IDST";
State random_state(mt19937&r,int k){
    W n=W(r())<<32;n|=r();
    return {n&(~0ull>>(64-4*k)),U(r()%32),0};
}
Job trace(int id,int k,int mode,int mix,int N,int seed){
    Job b{id,k,mode,mix,N,mode==0?1:mode==1?64:16};
    mt19937 r(4387+seed+811*id);
    for(int i=0;i<N/b.L;i++)b.roots.push_back(random_state(r,k));
    bool bias=false;
    for(int i=0;i<N;i++){
        if(mix!=4||i%16==0)bias=r()%8!=0;
        U e=r()%18;
        if(mix&&bias)e=mix==2?r()%8:mix==3?8+r()%7:15+r()%3;
        b.act.push_back({(uint8_t)(r()%k),(uint8_t)e,(uint8_t)(r()%array{1,4,1,2,8}[mix]==0)});
    }
    return b;
}
// Reference unpacks ternary visibility decisions. Does not use apply(), raw(), tables or repair().
bool scalar(State &s,int K,int j,int e){
    int cells[33]={};
    for(int a=0;a<2*K;a++)cells[a]=s.n>>(a*2)&3;
    int &distal=cells[2*K];distal=s.t%4;
    int g=s.t/4%2,r=s.t/8%2,d=s.t/16;
    bool ok=true;
    if(e<12)cells[e>=8?2*K:j*2+e/4]=e%4;
    if(e==12){
        if(distal&&cells[2*j]){distal=cells[2*j];cells[2*j]=0;}else ok=false;
    }
    if(e==13)g=1-g;
    if(e==14)g=r;
    if(e==15||e==16)r=e-15;
    if(e==17)d=1-d;
    s.n=0;s.t=distal+4*g+8*r+16*d;s.y=0;
    for(int a=2*K-1;a>=0;a--){
        s.n=4*s.n+cells[a];
        int contact=distal;
        if(cells[a])contact=cells[a];
        if(contact>=2&&contact-2==g)s.y+=1u<<(2*(a/2));
    }
    return ok;
}
void oracle(Job&b){
    U feedback=0;W sum=0;
    for(int i=0;i<b.N;i++){
        int step=i%b.L;
        if(!step)feedback=0;
        int from=-1;
        if(b.mode==1&&step)from=i-1;
        if(b.mode==3&&step%4)from=i-step%4;
        State x=from<0?b.roots[i/b.L]:b.ref[from].after;
        auto a=b.act[i];
        U j=(a.j+feedback)%b.k,e=a.e;
        if(b.mode==1&&e<8)e=(e&4)|((e+feedback)%4);
        State z=x;
        bool ok=scalar(z,b.k,j,e);
        b.ref.push_back({x,z,j,e,ok});
        if(b.mode==1&&a.q)feedback=z.y;
        sum+=W(i+1)*((a.q?W(z.y)*2:0)+ok);
    }
    b.result=sum;
}
bool valid_transition(Expected p,State x,State z,Command c,bool ok,bool need){
    return p.before.n==x.n&&p.before.t==x.t&&p.j==c.j&&p.e==c.e&&p.ok==ok&&
           p.after.n==z.n&&p.after.t==z.t&&(!need||p.after.y==z.y);
}
template<int M,int K,bool V> __declspec(noinline) W evaluate(const Job &b){
    W sum=0;
    int idx=0;
    for(auto root:b.roots){
        init<M,K>(root);
        U feed=0;
        auto edge=[&](State x,bool valid=true) __attribute__((always_inline)){
            auto a=b.act[idx];
            Command c{(a.j+feed)&(K-1),a.e};
            if(b.mode==1&&c.e<8)c.e=(c.e&4)|((c.e+feed)&3);
            State z=x;
            bool ok=apply(z,c);
            if(M==Hybrid&&!valid&&a.q)z.y=quick<K>(z);
            else repair<M,K>(z,x,c,ok,a.q);
            if constexpr(V){
                auto p=b.ref[idx];
                if(!valid_transition(p,x,z,c,ok,a.q||(M>=Increment&&M<=Predict&&M!=Hybrid))){
                    fprintf(stderr,"FAIL %s %d %d\n",names[M],b.id,idx);abort();
                }
            }
            if(b.mode==1&&a.q)feed=z.y;
            sum+=W(++idx)*((a.q?W(z.y)*2:0)+ok);
            return z;
        };
        if(b.mode==0)edge(root);
        if(b.mode==1){
            bool valid=true;
            for(int h=0;h<64;h++){
                root=edge(root,valid);
                valid=b.act[idx-1].q;
            }
        }
        if(b.mode==2)for(int h=0;h<16;h++)edge(root);
        if(b.mode==3)for(int h=0;h<4;h++){
            auto child=edge(root);
            bool valid=b.act[idx-1].q;
            for(int j=0;j<3;j++)edge(child,valid);
        }
    }
    return sum;
}
using Fn=W(*)(const Job&);
template<int K,bool V,size_t... I> auto methods(index_sequence<I...>){
    return array<Fn,Methods>{evaluate<I,K,V>...};
}
template<bool V> auto get(int k){
    auto seq=make_index_sequence<Methods>();
    return k==1?methods<1,V>(seq):k==4?methods<4,V>(seq):methods<16,V>(seq);
}
int policy[54];
__declspec(noinline) W selectBatch(const Job&b){
    // Inputs supplied in the workload descriptor. No trace scan.
    int m=policy[b.id];
    static constexpr auto seq=make_index_sequence<Methods>();
    static const auto one=methods<1,false>(seq),four=methods<4,false>(seq),many=methods<16,false>(seq);
    return (b.k==1?one:b.k==4?four:many)[m](b);
}
bool same(State x,State y){return x.n==y.n&&x.t==y.t&&x.y==y.y;}
void tests(){
    int failures=0;
    for(U v=0;v<512;v++)for(U e=0;e<18;e++){
        State a{v&15,v>>4,0};State x=a;
        bool ok=scalar(x,1,0,e);
        State z=a;bool yes=apply(z,{0,e});
        assert(yes==ok&&z.n==x.n&&z.t==x.t&&x.y==small[raw(z,0)&127]&&::forward[v&255][e]==x.y);
        assert(skip[v][e]==(full[v]==x.y));
        if(static_hold[e])assert(full[v]==x.y);
        if(e==12)for(int b=0;b<16;b++){
            State u{(v&15)|W(b<<4),v>>4,0};
            scalar(u,2,0,e);
            U q=b|(v&496);
            U exp=ok?::forward[q&255][8+(z.t&3)]:full[q];
            assert((u.y>>2)==exp);
        }
    }
    for(U defect=0;defect<5;defect++){
        U e=array<U,5>{2,10,12,1,2}[defect];
        State a{0,0,0},z=a;
        bool ok=scalar(z,4,0,e);
        Expected p{a,z,0,e,ok};
        assert(valid_transition(p,a,z,{0,e},ok,true));
        if(defect==0)z.y=0;
        if(defect==1)z.y&=3;
        if(defect==2)ok=true;
        if(defect==3)a=z; // parent overwritten by earlier assignment
        if(defect==4)z.y=small[2^64];
        failures+=!valid_transition(p,a,z,{0,e},ok,true);
    }
    assert(failures==5);
    fprintf(stderr,"local 9216, broadcast capture 8192, controls %d PASS\n",failures);
    for(int k:{1,4,16}){
        Job b{-1,k,0,0,k*512*18,1};
        for(int i=0;i<k;i++)for(U v=0;v<512;v++)for(U e=0;e<18;e++){
            W lanes=0;
            for(int j=0;j<k;j++)lanes|=W((v+j-i+16)&15)<<(4*j);
            b.roots.push_back({lanes,v/16,0});
            b.act.push_back({(uint8_t)i,(uint8_t)e,1});
        }
        oracle(b);
        for(auto fn:get<true>(k))assert(fn(b)==b.result);
        for(auto fn:get<false>(k))assert(fn(b)==b.result);
        fprintf(stderr,"K%d embedded local edges %d PASS\n",k,b.N);
    }
}
int main(int argc,char**argv){
    assert(argc>=2);
    DWORD_PTR mask,sys;assert(GetProcessAffinityMask(GetCurrentProcess(),&mask,&sys));
    assert(SetThreadAffinityMask(GetCurrentThread(),mask&-mask));
    LARGE_INTEGER freq;QueryPerformanceFrequency(&freq);
    fprintf(stderr,"CPU %lu QPC %lld sizes %zu %zu\n",GetCurrentProcessorNumber(),freq.QuadPart,sizeof(State),sizeof(Action));
    tests();
    string phase=argv[1];
    bool dev=phase=="dev",check=phase=="check",tune=phase=="short"||phase=="long";
    assert(check||tune||dev||phase=="test");
    if(!dev&&!check){
        FILE*f=fopen("policy.txt","r");assert(f);
        for(auto&i:policy)assert(fscanf(f,"%d",&i)==1&&i>=0&&i<Methods);
        fclose(f);
    }
    vector<Job> jobs;
    int id=0;
    for(int k:{1,4,16})for(int mode=0;mode<4;mode++)for(int mix=0;mix<5;mix++){
        if(mode==3&&mix<2)continue;
        int key=id++;
        if(!check&&dev!=(mix<2))continue;
        auto a=trace(key,k,mode,mix,phase=="short"?2048:32768,tune?70000:30000);
        oracle(a);
        for(auto fn:get<true>(k))assert(fn(a)==a.result);
        for(auto fn:get<false>(k))assert(fn(a)==a.result);
        if(!dev&&!check)assert(selectBatch(a)==a.result);
        if(check){
            int demand=0,broad=0,accept=0,changed=0;
            for(int i=0;i<a.N;i++){
                auto &p=a.ref[i];
                demand+=a.act[i].q;
                broad+=p.e>=8&&p.e<=14;
                accept+=p.ok;
                State old=p.before;scalar(old,k,0,17);
                changed+=old.y!=p.after.y;
            }
            printf("%d,%d,%c,%s,%d,%d,%d,%d,%llu\n",key,k,modeName[mode],mixname[mix],demand,broad,accept,changed,a.result);
        }
        vector<Expected>().swap(a.ref);
        jobs.push_back(move(a));
    }
    fprintf(stderr,"all %zu traces x %d methods PASS\n",jobs.size(),Methods);
    if(check)return 0;
    puts("id,k,mode,mix,trial,order,method,n,ns,sum");
    mt19937 r(87623+(dev?1:tune?2:3));
    int blocks=tune?3:dev?7:13;
    for(int block=0;block<=blocks;block++){
        shuffle(jobs.begin(),jobs.end(),r);
        for(auto&b:jobs){
            auto table=get<false>(b.k);
            vector<int> order(Methods+(tune?0:dev?1:2));iota(order.begin(),order.end(),0);
            shuffle(order.begin(),order.end(),r);
            int pos=0;
            for(int j:order){
                Fn run=j==Methods?table[Arithmetic]:j==Methods+1?selectBatch:table[j];
                W start=nanos();
                W sum=run(b);
                W delta=nanos()-start;
                assert(sum==b.result);
                printf("%d,%d,%c,%s,%d,%d,%s,%d,%llu,%llu\n",b.id,b.k,modeName[b.mode],mixname[b.mix],block,pos++,j==Methods?"duplicate":j==Methods+1?"selector":names[j],b.N,delta,sum);
            }
        }
    }
}

