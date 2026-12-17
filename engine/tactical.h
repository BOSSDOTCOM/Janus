#pragma once
#include "board.h"
#include <algorithm>
#include <array>

namespace janus {
using core::Board;
using core::Move;
using core::U;
constexpr int values[]={100,320,330,500,900,0,0};
constexpr int infinity=32000,mate=30000,unused=99999;
inline int key(Move m){return 512*m.from+8*m.to+m.promo;}
inline int rank_of(Move m){return key(m)-32768*(values[m.victim]+(m.promo?values[m.promo]:0));}
inline unsigned char count_table[107648];
inline void initialize(){
    core::init();
    for(unsigned i=0;i<107648;i++)count_table[i]=std::popcount(core::geometry::attacks[i]);
}
inline int evaluate(const Board& b){
    int v=0;
    for(int c=0;c<2;c++){
        auto a=b.bb[c];
        int score=0;
        for(int i=0;i<5;i++)score+=values[i]*std::popcount(a[i]);
        for(int f=0;f<2;f++){
            U sliders=a[3-f]|a[4];
            while(sliders)score+=count_table[core::index(f,core::geometry::take(sliders),core::occ(b))];
        }
        v+=b.side==c?score:-score;
    }
    return v;
}
struct Result {
    int score=0,nodes=0,cuts=0,evals=0;
    bool operator==(const Result&) const=default;
};
struct Silent {
    void enter(int,int,int,int,int){}
    void leave(int,int,int,int,int){}
    void edge(Move){}
    void restored(const Board&,Move,const Board&){}
    void scored(){}
    void wrote(int){}
    void sorted(int){}
    void terminalProbe(){}
};
template<class O> inline void order(Move* ms,int n,O& obs){
    obs.sorted(n);
    for(int i=1;i<n;i++){
        Move m=ms[i];int j=i;
        while(j){
            obs.scored();obs.scored();
            if(rank_of(ms[j-1])<=rank_of(m))break;
            ms[j]=ms[j-1];obs.wrote(1);--j;
        }
        ms[j]=m;obs.wrote(1);
    }
}
// The default provider keeps checker evidence local to the immutable board.
// Each caller owns its move array. Stack unwinding restores the parent.
struct Legal {
    Move ms[256];
    int n=0,at=0;
    template<class O> int prepare(const Board& b,U checks,int left,int beta,int& eval,U&,int,O& obs){
        if(left)n=core::generate_known(b,ms,true,checks);
        if(!n){
            if(left&&checks)return 1;
            obs.terminalProbe();
            if(!core::exists_known(b,checks))return checks?1:2;
        }
        if(!left||!checks)eval=evaluate(b);
        if(left&&eval<beta)order(ms,n,obs);
        else if(left&&checks)order(ms,n,obs);
        return 0;
    }
    template<class O> bool next(const Board&,Move& m,O&){
        if(at==n)return false;
        m=ms[at++];return true;
    }
};
template<class Provider,class O>
int visit(const Board& b,int left,int ply,int lo,int hi,Result& r,O& obs,U& hint,int incoming){
    int id=r.nodes++;
    obs.enter(id,incoming,ply,lo,hi);
    Provider p;
    int ev=unused;
    U checks=core::checkers(b);
    int state=p.prepare(b,checks,left,hi,ev,hint,id,obs);
    auto finish=[&](int v,int cut){
        r.cuts+=cut!=0;obs.leave(id,ev,v,cut,state);return v;
    };
    if(state)return finish(state==1?ply-mate:0,0);
    int best=-infinity;
    if(ev!=unused){
        r.evals++;best=ev;
        if(!left)return finish(best,0);
        if(best>=hi)return finish(best,1);
        lo=std::max(lo,best);
    }
    Move m;U sibling=0;
    while(p.next(b,m,obs)){
        obs.edge(m);
        Board child=core::play(b,m);
        int v=-visit<Provider>(child,left-1,ply+1,-hi,-lo,r,obs,sibling,key(m));
        obs.restored(b,m,child);
        best=std::max(best,v);
        if(best>=hi)return finish(best,2);
        lo=std::max(lo,best);
    }
    return finish(best,0);
}
template<class Provider=Legal,class O>
Result run(const Board& b,int depth,int lo,int hi,O& obs){
    if(depth<0||depth>4||lo>=hi||lo< -infinity||hi>infinity)
        throw std::invalid_argument("finite search contract");
    Result r;U hint=0;
    r.score=visit<Provider>(b,depth,0,lo,hi,r,obs,hint,-1);
    return r;
}
inline Result tactical(const Board& b,int depth,int lo=-infinity,int hi=infinity){
    Silent s;return run(b,depth,lo,hi,s);
}
}
