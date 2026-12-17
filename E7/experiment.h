#pragma once
#include "../engine/search.h"
#include <fstream>
#include <iostream>
#include <chrono>
#include <numeric>
#include <map>
#include <random>
#include <limits>
using namespace std;
using namespace janus;
using namespace janus::full;
namespace e7 {
inline void need(bool ok,const string& message){if(!ok)throw runtime_error(message);}
inline long long clock_ns(){return chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now().time_since_epoch()).count();}
constexpr auto initial="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
struct Game{string group,id;Path path;};
inline vector<Game> read(string arm){
    ifstream stream("data/"+arm+".txt");
    string group,id,fen,line;vector<Game> games;
    while(getline(stream,group,'|')){
        getline(stream,id,'|');getline(stream,fen,'|');getline(stream,line);
        Path p=start(core::parse(initial));
        istringstream moves(line);string m;
        while(moves>>m)append(p,core::rules::parse_move(p.back().b,m));
        need(core::fen(p.back().b)==fen,"replay "+id);
        games.push_back({group,id,std::move(p)});
    }
    need(!games.empty(),"missing "+arm);
    return games;
}
enum Policy {Key,Capture,Exchange,Principal,Hash,Kills,Hist,Combo,CombinedSEE,Direct,Skip,Buy,Simple,Historical,Parity,Flip,Learn,PolicyCount};
const char* names[]={"key","capture","see","pv","hash","killer","history","combo","comboSEE","direct","skip","buy","simple","historical","parity","random","axiom"};
inline int mode(string name){
    for(int i=0;i<PolicyCount;i++)if(name==names[i])return i;
    throw runtime_error("bad policy "+name);
}
constexpr int strategies[]={0,cap,cap|see,cap|pv,cap|tt,cap|killer,cap|history,combined,combined|see};
constexpr const char* features="depth,men,pawns,check,material,legal,captures,queen,absScore,shift,changed,nodes,gen,cut,firstRate,ttRate,spread,tipCapture";
using Features=array<int,18>;
#ifdef FROZEN
#include "fit/compiled.h"
#endif
struct Rule{int f=-1,threshold=0,yes=0,no=0;};
struct Model{
    vector<Rule> nodes;int permille=500;
    void load(const string& file){
        ifstream fi(file);Rule a;
        nodes.clear();need(bool(fi>>permille)&&permille>=0&&permille<=1000,"rate");
        while(fi>>ws&&!fi.eof()){
            need(nodes.size()<127&&bool(fi>>a.f>>a.threshold>>a.yes>>a.no),"bad model");
            nodes.push_back(a);
        }
        need(!nodes.empty(),"model");
        for(int i=0;i<int(nodes.size());i++){
            auto z=nodes[i];
            if(z.f==-1)need(z.yes==0||z.yes==1,"leaf");
            else need(z.f>=0&&z.f<18&&min(z.yes,z.no)>i&&max(z.yes,z.no)<int(nodes.size()),"branch");
        }
    }
    int choose(const Features& f)const{
        int i=0;while(nodes[i].f>=0){
            auto&z=nodes[i];i=f[z.f]<=z.threshold?z.yes:z.no;
        }
        return nodes[i].yes;
    }
};
struct Report{
    Stats end,pre,mid;
    Answer answer;
    Features x{};
    bool bought=false;
    U fingerprint=0;
};
inline int head(const Answer& a){return a.line.length?a.line.moves[0]:-1;}
struct Inspect:NoEvents{
    int moves=0,captures=0,top=-1,best=-1,next=-infinity,rank=0;
    void before(const Board&,int p,int,int,int,int n,int i,Move m,U){
        if(p)return;
        if(!i){moves=n;top=key(m);}
        captures+=m.capture;
    }
    void after(int p,int k,int i,int v,U,U,int){
        if(p)return;
        if(i==0||v>best){if(i)next=best;best=v;rank=i;}
        else next=max(next,v);
        (void)k;
    }
};
inline Features info(const Search& s,int d,const Inspect& root,const Answer& a,const Answer& old){
    auto& b=s.past.back().b;auto&t=s.stats;
    int mat=0;
    for(int i=0;i<5;i++)mat+=values[i]*(popcount(b.bb[0][i])-popcount(b.bb[1][i]));
    int m=head(a);
    return {d,popcount(core::occ(b)),popcount(b.bb[0][0]|b.bb[1][0]),core::in_check(b),abs(mat),
        root.moves,root.captures,popcount(b.bb[0][4]|b.bb[1][4]),abs(a.value),
        old.line.length?abs(a.value-old.value):0,old.line.length&&head(old)!=m,int(t.nodes),int(t.generated),
        int(t.cuts),int(100*t.first/max<U>(1,t.cuts)),int(100*t.hits/max<U>(1,t.probes)),
        root.moves>=2?root.best-root.next:0,m>=0&&bool(b.colors[b.side^1]&(1ull<<((m/8)%64)))};
}
template<class Obs>
Report solve(const Path& path,int d,int eval,int policy,const Model& model,Obs& events,bool record=false,int probe=-1,int child=-1,int force=-1){
    int flags=policy<=CombinedSEE?strategies[policy]:combined;
    Search s(path,flags,1,eval);
    Answer a{},old{};Inspect root;
    Report r;
    bool fork=policy>=Skip;
    if(policy!=Direct){
        for(int j=1;j<=d-2;++j){
            old=a;
            if(j==d-2&&(record||policy==Learn||policy==Simple||policy==Historical))
                a=s.iteration(j,-infinity,infinity,root);
            else a=s.search(j);
        }
        if(fork){
            if(record||policy==Learn||policy==Simple||policy==Historical)r.x=info(s,d,root,a,old);
            if(policy==Learn){
#ifdef FROZEN
                r.bought=chosen(r.x);
                if(record)need(model.choose(r.x)==r.bought,"compiled decision");
#else
                r.bought=model.choose(r.x);
#endif
            }
            else if(policy==Simple)r.bought=r.x[3]||r.x[6]>=3;
            else if(policy==Historical)r.bought=r.x[10]||r.x[14]<80;
            else if(policy==Parity)r.bought=d%2;
            else if(policy==Flip)r.bought=core::rules::term(unsigned(path.back().hash)^61973)%1000<U(model.permille);
            else r.bought=policy==Buy;
        }else r.bought=true;
        r.pre=s.stats;
        r.fingerprint=s.stats.nodes*65537+unsigned(a.value)*31ull+unsigned(head(a));
        if(r.bought&&d>=2)s.search(d-1);
    }
    r.mid=s.stats;s.final=true;s.probeKey=probe;s.forceChild=child;s.forcedReply=force;
    r.answer=s.iteration(d,-infinity,infinity,events);
    r.end=s.stats;return r;
}
inline void verify(const Path& path,const Report&r){
    auto check=path.back().b;
    for(int j=0;j<r.answer.line.length;j++){
        int k=r.answer.line.moves[j];
        Move m=core::rules::legal_move(check,k/512,(k/8)%64,k%8);
        check=core::play(check,m);
    }
    need(r.answer.line.length>0,"no root choice");
}
}
