#pragma once
// Janus E9. Exact bounded PVS, no reductions. Initialize core before use.
// Path must be an immutable, valid played history using full::start/append.
// Its lifetime bounds every score entry. No transposition score escapes solve().
#include "search.h"
#include "admission.h"

namespace janus::proof {
struct Result {full::Answer answer; U visits;};

namespace detail {
struct Reply {int score; bool backed;};
struct Slot {
    Board board;
    unsigned short trail[full::maxply];
    int ply=-1,depth=0,q=0;
    int lower=-infinity,upper=infinity;
};
class Worker {
    full::Search state;
    std::vector<Slot> cache;
    unsigned short trail[full::maxply]{};
    U count=0;

    bool compatible(const Slot& x,int p,int d,int q) const {
        const Board& b=state.path[p].b;
        if(x.ply!=p||x.depth!=d||x.q!=q||x.board!=b)return false;
        // A third occurrence requires at least eight reversible plies.
        if(b.half<8-d-q)return true;
        return std::equal(trail,trail+p,x.trail);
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
                    slot->board=board;
                    slot->depth=d;slot->q=q;slot->ply=p;
                    std::copy_n(trail,p,slot->trail);
                    slot->lower=-infinity;slot->upper=infinity;
                }
                if(backed||v>initial)slot->lower=std::max(slot->lower,v);
                if(backed||v<b)slot->upper=std::min(slot->upper,v);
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
} // namespace janus::proof
