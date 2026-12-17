#pragma once
#include "../search.h"
#include "../admission.h"
#include <atomic>
#include <chrono>
#include <thread>
#include <iostream>
#include <memory>

namespace janus::play {
using Clock=std::chrono::steady_clock;
using ms=std::chrono::milliseconds;
using us=std::chrono::microseconds;
constexpr int maxDepth=48, maxQ=4, horizon=maxDepth+maxQ;
static_assert(horizon<mate-28000);
struct Options {
    int slots=4092,q=4,overhead=5;
    bool positional=true,strict=false,skip=false,diagnostics=false;
};
struct Job {
    Options config;
    full::Path past;
    std::vector<int> only;
    int depth=maxDepth;
    U nodes=~U(0);
    Clock::time_point start=Clock::now(),soft=Clock::time_point::max(),hard=soft;
    bool infinite=false;
    std::atomic<bool> stopped{false};
    void budget(int fixed,int left,int inc,int moves){
        if(fixed<0&&left<0)return;
        int limit=fixed>=0?fixed:left;
        int reserve=fixed>=0?std::min(config.overhead,limit/5):config.overhead;
        int available=std::max(0,limit-reserve);
        int goal=fixed>=0?available:std::min(available,available/(moves?moves:30)+inc*3/4);
        soft=start+ms(goal);
        hard=start+ms(fixed>=0?available:std::min(available,goal*3));
    }
    long long elapsed()const{return std::chrono::duration_cast<us>(Clock::now()-start).count();}
    bool allowed(int k)const{return only.empty()||std::find(only.begin(),only.end(),k)!=only.end();}
};
struct Line {
    int length=0;
    int moves[horizon];
    void set(int k,const Line& rest){
        length=1+rest.length;
        moves[0]=k;
        std::copy_n(rest.moves,rest.length,moves+1);
    }
};
inline std::string uci(int k){
    if(k<0)return "0000";
    std::string s;
    for(int i:{k/512,k/8%64}){s+=char('a'+i%8);s+=char('1'+i/8);}
    if(k%8)s+=" nbrq"[k%8];
    return s;
}
// Both existing evaluators depend on placement and turn only.
namespace learned {
#include "weights.h"
}
struct Evaluator {
    bool positional;
    static constexpr bool safe_to_share=true;
    int operator()(const Board& b)const{return positional?learned::fast<false>(b):evaluate(b);}
};
struct Trace {
    U evals=0,probes=0,hits=0,writes=0,replayed=0,retries=0,qnodes=0;
};
struct Stop {};
void publish(const std::string& text);
struct Reply {int score; bool backed;};

// Root-local. Only nonroot full nodes. Eligible iterations end at depth seven.
// Lane six contains p, d and a rejection tag until ply six, then
// the final move marked by bit 15. At ply six d can only be one.
struct Slot {
    unsigned short path[6];
    short lower,upper;
    void remember(const unsigned short* trail,int p,int d,U hash){
        std::copy_n(trail,p,path);
        path[5]=p==6?(trail[5]|32768):((hash>>55)<<6)|(d<<3)|p;
        lower=-infinity;
        upper=infinity;
    }
};
static_assert(sizeof(Slot)==16);
// Rebuild exclusively from previously generated legal moves, never from
// external data. This cannot run concurrently with mutation of the table.
inline Board replay(Board b,const Slot& rec,int p,int first){
    using namespace core::geometry;
    for(int i=first;i<p;i++){
        int k=rec.path[i]&32767;
        int s=k>>9,t=(k>>3)&63;
        auto own=b.bb[b.side];
        unsigned char piece=(own[5]&sq(s))?5:target_type(own,sq(s));
        bool ep=piece==0&&t==b.ep;
        unsigned char victim=ep?0:(b.colors[!b.side]&sq(t))?target_type(b.bb[!b.side],sq(t)):6;
        unsigned char kind=ep?1:piece==5&&std::abs(s-t)==2?2:0;
        b=core::play(b,{s,t,k&7,victim!=6,piece,victim,kind});
    }
    return b;
}
template<bool Inspect> class Worker {
    Job& job;
    Evaluator eval;
    std::vector<Slot> cache;
    unsigned short trail[horizon]{};
    full::Frame path[horizon+1];
    full::Entry table[2048]{};
    int killers[horizon][2]{},hist[2][4096]{};
    Line previous;
    U count=0;
    Trace trace;
    bool draw(int p)const{
        const auto& [b,h]=path[p];
        if(b.half>=100||core::rules::insufficient(b))return true;
        int seen=1;
        for(int i=p-2;b.half>=8&&i>=p-b.half;i-=2){
            if(i<0&&size_t(-i)>=job.past.size())break;
            auto& f=i>=0?path[i]:job.past[job.past.size()-1-size_t(-i)];
            if(f.hash==h&&core::rules::same_position(b,f.b)&&++seen==3)return true;
        }
        return false;
    }
    void checkpoint(){
        if(job.stopped.load(std::memory_order_relaxed)||Clock::now()>=job.hard)throw Stop{};
    }
    int score(const Board& b){
        if constexpr(Inspect)++trace.evals;
        return eval(b);
    }
    bool compatible(const Slot& rec,int p,int d,int q) {
        const auto& f=path[p];
        if(p==6){
            if(d!=1||rec.path[5]<32768)return false;
        }else if(rec.path[5]!=(((f.hash>>55)<<6)|(d<<3)|p))return false;
        int j=0;
        while(j<p&&(rec.path[j]&32767)==trail[j])++j;
        if(j==p)return true;
        // Alternative histories require an exact state and no possible repetition.
        if(f.b.half>=8-d-q)return false;
        if constexpr(Inspect)trace.replayed+=p-j;
        Board stored=replay(path[j].b,rec,p,j);
        if(job.config.strict)return stored==f.b;
        return stored.half<8-d-q&&core::rules::same_position(stored,f.b);
    }
    int priority(const Board& b,Move m,int p,int previous,int transposed) const {
        const int k=key(m);
        if(k==previous)return 9000000;
        if(k==transposed)return 8000000;
        if(m.capture||m.promo)return admission::capture_score(b,m);
        if(k==killers[p][0])return 3000000;
        if(k==killers[p][1])return 2000000;
        return admission::quiet_score(hist[b.side][k/8]);
    }
    Reply prove(int p,int d,int q,int a,int b,bool follow,Line& line){
        if(count>=job.nodes)throw Stop{};
        if(!(count&63))checkpoint();
        ++count;
        if constexpr(Inspect)trace.qnodes+=!d;
        line.length=0;
        const auto& frame=path[p];
        const auto& board=frame.b;
        const int initial=a;
        // At D8+ even a shallow-looking path cannot carry the iteration metadata.
        Slot* slot=Evaluator::safe_to_share&&d&&p&&p+d<=7&&!cache.empty()?&cache[frame.hash%cache.size()]:nullptr;
        if constexpr(Inspect)trace.probes+=slot!=nullptr;
        if(slot&&(slot->upper<=a||slot->lower>=b)&&compatible(*slot,p,d,q)){
            if constexpr(Inspect)++trace.hits;
            // A cutoff needs no line. An exact principal child does.
            if(slot->upper<=a)return {slot->upper,false};
            if(slot->lower>=b)return {slot->lower,false};
        }
        auto finish=[&](int v,bool backed)->Reply{
            if(slot){
                if constexpr(Inspect)++trace.writes;
                // A descendant can evict this address, so validate again.
                if(!compatible(*slot,p,d,q)){
                    slot->remember(trail,p,d,frame.hash);
                }
                if(backed||v>initial)slot->lower=std::max<int>(slot->lower,v);
                if(backed||v<b)slot->upper=std::min<int>(slot->upper,v);
                if(slot->lower>slot->upper)throw std::logic_error("contradictory search bounds");
            }
            return {v,backed};
        };
        auto check=core::checkers(board);
        if((!d&&!q)||draw(p)){
            if(!core::exists_known(board,check))return finish(check?p-mate:0,true);
            if(draw(p))return finish(0,true);
            return finish(score(board),true);
        }
        Move moves[256];
        int n=core::generate_known(board,moves,!d,check);
        if(!n&&(d||check||!core::exists_known(board,check)))return finish(check?p-mate:0,true);
        if(!p&&!job.only.empty()){
            n=int(std::remove_if(moves,moves+n,[&](Move m){return !job.allowed(key(m));})-moves);
            if(!n)throw std::logic_error("no allowed root");
        }
        int best=-infinity,choice=-1;
        bool known=false;
        if(!d&&!check){
            best=score(board);
            known=true;
            if(best>=b)return finish(best,n==0);
            a=std::max(a,best);
        }
        auto& hint=table[frame.hash%2048];
        int pv=follow&&p<previous.length?previous.moves[p]:-1;
        int tt=hint.key==frame.hash?hint.move:-1;
        full::Ranked list[256];
        for(int i=0;i<n;++i)list[i]={moves[i],d?priority(board,moves[i],p,pv,tt):-rank_of(moves[i])};
        std::sort(list,list+n,[](auto x,auto y){
            return x.score==y.score?key(x.m)<key(y.m):x.score>y.score;
        });
        for(int i=0;i<n;++i){
            Move m=list[i].m;
            int k=key(m);
            trail[p]=static_cast<unsigned short>(k);
            auto& child=path[p+1];
            child.b=core::play(board,m);
            child.hash=core::rules::update_key(frame.hash,board,m,child.b);
            Line sub;
            bool scout=d&&i&&b>a+1;
            auto request=[&](int ceiling){
                return prove(p+1,d?d-1:0,d?q:q-1,-ceiling,-a,k==pv,sub);
            };
            Reply r=request(scout?a+1:b);
            if(scout&&-r.score>a&&-r.score<b){if constexpr(Inspect)++trace.retries;r=request(b);}
            if(-r.score>best){
                best=-r.score;choice=k;known=r.backed;
                line.set(k,sub);
            }
            if(best>=b){
                known=known&&i+1==n;
                if(d&&!m.capture&&!m.promo){
                    auto& killers=this->killers[p];
                    if(k!=killers[0]){killers[1]=killers[0];killers[0]=k;}
                    int& history=hist[board.side][k/8];
                    history+=d*d-(history*d*d)/16384;
                }
                break;
            }
            a=std::max(a,best);
        }
        if(d&&choice>=0)hint={frame.hash,choice};
        return finish(best,known);
    }

public:
    explicit Worker(Job& j):job(j),eval{j.config.positional},cache(j.config.slots){
        path[0]=j.past.back();
    }
    void execute(int& bestMove){
        U completed=0;
        int last=0;
        try{
            for(int d=1;d<=job.depth;++d){
                if(job.config.skip&&d==job.depth-1)continue;
                checkpoint();
                Line line;
                auto root=prove(0,d,job.config.q,-infinity,infinity,true,line);
                if(!root.backed)throw std::logic_error("unproved root");
                if(line.length)bestMove=line.moves[0];
                completed=count;
                last=d;
                previous.length=line.length;
                std::copy_n(line.moves,line.length,previous.moves);
                auto elapsed=job.elapsed();
                int v=root.score;
                std::ostringstream out;
                out<<"info depth "<<d<<" score ";
                if(std::abs(v)>=mate-horizon)out<<"mate "<<((v<0?-1:1)*((mate-std::abs(v)+1)/2));
                else out<<"cp "<<v;
                out<<" nodes "<<count<<" time "<<elapsed/1000<<" nps "<<count*1000000/std::max(1LL,elapsed);
                if(line.length)out<<" pv";
                for(int i=0;i<line.length;++i)out<<' '<<uci(line.moves[i]);
                publish(out.str());
                if(!line.length||Clock::now()>=job.soft)break;
            }
        }catch(const Stop&){}
        if constexpr(Inspect){
            std::ostringstream out;
            out<<"info string report depth "<<last<<" us "<<job.elapsed()<<" total "<<count
               <<" completed "<<completed<<" evals "<<trace.evals<<" qnodes "<<trace.qnodes
               <<" probes "<<trace.probes<<" hits "<<trace.hits<<" writes "<<trace.writes
               <<" replay "<<trace.replayed<<" retries "<<trace.retries<<" worker "<<sizeof(*this)
               <<" table "<<cache.size()*sizeof(Slot);
            publish(out.str());
        }
    }
};
} // janus::play

