#pragma once
// Janus E10. Exact bounded PVS, no reductions. Initialize core before use.
// Path must be an immutable, valid played history using full::start/append.
// Its lifetime bounds every score entry. No transposition score escapes solve().
#include "search.h"
#include "admission.h"

namespace janus::compact_proof {
struct Result {full::Answer answer; U visits;};

namespace detail {
struct Reply {int score; bool backed;};
// Root-local. Only nonroot full nodes. Maximum full depth SEVEN.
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
inline Board replay(Board b,const Slot& rec,int p){
    using namespace core::geometry;
    for(int i=0;i<p;i++){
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
class Worker {
    full::Search state;
    std::vector<Slot> cache;
    unsigned short trail[full::maxply]{};
    U count=0;

    bool compatible(const Slot& rec,int p,int d,int q) const {
        const auto& f=state.path[p];
        if(p==6){
            if(d!=1||rec.path[5]<32768)return false;
        }else if(rec.path[5]!=(((f.hash>>55)<<6)|(d<<3)|p))return false;
        int j=0;
        while(j<p&&(rec.path[j]&32767)==trail[j])++j;
        if(j==p)return true;
        // Alternative histories require an exact state and no possible repetition.
        return f.b.half<8-d-q&&replay(state.path[0].b,rec,p)==f.b;
    }
    int priority(const Board& b,Move m,int p,int previous,int transposed) const {
        const int k=key(m);
        if(k==previous)return 9000000;
        if(k==transposed)return 8000000;
        if(m.capture||m.promo)return admission::capture_score(b,m);
        if(k==state.killers[p][0])return 3000000;
        if(k==state.killers[p][1])return 2000000;
        return admission::quiet_score(state.hist[b.side][k/8]);
    }
    Reply prove(int p,int d,int q,int a,int b,bool follow,full::Line& line){
        ++count;
        line.length=0;
        const auto& frame=state.path[p];
        const auto& board=frame.b;
        const int initial=a;
        Slot* slot=d&&p?&cache[frame.hash%cache.size()]:nullptr;
        if(slot&&compatible(*slot,p,d,q)){
            // A cutoff needs no line. An exact principal child does.
            if(slot->upper<=a)return {slot->upper,false};
            if(slot->lower>=b)return {slot->lower,false};
        }
        auto finish=[&](int v,bool backed)->Reply{
            if(slot){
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
        if((!d&&!q)||state.draw(p)){
            if(!core::exists_known(board,check))return finish(check?p-mate:0,true);
            if(state.draw(p))return finish(0,true);
            return finish(state.evalMode?full::positional(board):evaluate(board),true);
        }
        Move moves[256];
        int n=core::generate_known(board,moves,!d,check);
        if(!n&&(d||check||!core::exists_known(board,check)))return finish(check?p-mate:0,true);
        int best=-infinity,choice=-1;
        bool known=false;
        if(!d&&!check){
            best=state.evalMode?full::positional(board):evaluate(board);
            known=true;
            if(best>=b)return finish(best,n==0);
            a=std::max(a,best);
        }
        auto& hint=state.table[frame.hash%2048];
        int pv=follow&&p<state.previous.length?state.previous.moves[p]:-1;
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
            auto& child=state.path[p+1];
            child.b=core::play(board,m);
            child.hash=core::rules::update_key(frame.hash,board,m,child.b);
            full::Line sub;
            bool scout=d&&i&&b>a+1;
            auto request=[&](int ceiling){
                return prove(p+1,d?d-1:0,d?q:q-1,-ceiling,-a,k==pv,sub);
            };
            Reply r=request(scout?a+1:b);
            if(scout&&-r.score>a&&-r.score<b)r=request(b);
            if(-r.score>best){
                best=-r.score;choice=k;known=r.backed;
                line.set(k,sub);
            }
            if(best>=b){
                known=known&&i+1==n;
                if(d&&!m.capture&&!m.promo){
                    auto& killers=state.killers[p];
                    if(k!=killers[0]){killers[1]=killers[0];killers[0]=k;}
                    int& history=state.hist[board.side][k/8];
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
    Worker(const full::Path& history,int q,int evaluation)
        :state(history,full::combined,q,evaluation),cache(1024){}
    Result execute(int depth){
        if(depth<1||depth>7)throw std::invalid_argument("search depth");
        full::Answer out;
        for(int d=1;d<=depth;++d){
            if(d==depth-1)continue;
            Reply root=prove(0,d,state.qdepth,-infinity,infinity,true,out.line);
            if(!root.backed)throw std::logic_error("missing root witness");
            out.value=root.score;
            state.previous=out.line;
        }
        return {out,count};
    }
};
} // namespace detail
inline Result solve(const full::Path& history,int depth,int q=1,int evaluation=0){
    return detail::Worker(history,q,evaluation).execute(depth);
}
} // namespace janus::compact_proof
