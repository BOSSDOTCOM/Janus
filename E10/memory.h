#pragma once
#include "store.h"
namespace mem{
using proof::detail::Reply;
template<int M>class Worker {
    full::Search state;
    Bank<M> cache; int arch,eval;
    unsigned short trail[full::maxply]{};
    U count=0;

    int priority(const Board& b,Move m,int p,int previous,int transposed) const {
        const int k=key(m);
        if(k==previous)return 9000000;
        if(k==transposed)return 8000000;
        if(m.capture||m.promo)return arch==3?4000000+16*(values[m.victim]+(m.promo?values[m.promo]-100:0))-values[m.piece]:admission::capture_score(b,m);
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
        auto& root=state.path[0].b;
        U begin=count-1;
        int val;
        if(d&&p&&cache.get(root,board,trail,p,d,q,frame.hash,a,b,count,val))return {val,false};
        auto finish=[&](int v,bool backed)->Reply{
            if(d&&p)cache.put(root,board,trail,p,d,q,frame.hash,initial,b,v,backed,begin,count);
            return {v,backed};
        };
        auto evaluateHere=[&](){
            METER(cache.c.ev++;)
            return eval==2?slow(board):eval?full::positional(board):evaluate(board);
        };
        auto check=core::checkers(board);
        if((!d&&!q)||state.draw(p)){
            if(!core::exists_known(board,check))return finish(check?p-mate:0,true);
            if(state.draw(p))return finish(0,true);
            return finish(evaluateHere(),true);
        }
        Move moves[256];
        int n=core::generate_known(board,moves,!d,check);
        METER(cache.c.moves+=n;)
        if(!n&&(d||check||!core::exists_known(board,check)))return finish(check?p-mate:0,true);
        int best=-infinity,choice=-1;
        bool known=false;
        if(!d&&!check){
            best=evaluateHere();
            known=true;
            if(best>=b)return finish(best,n==0);
            a=std::max(a,best);
        }
        auto& hint=state.table[frame.hash%2048];
        int pv=follow&&p<state.previous.length?state.previous.moves[p]:-1;
        int tt=hint.key==frame.hash?hint.move:-1;
        METER(cache.c.hints+=tt>=0;)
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
            bool scout=d&&i&&b>a+1&&arch!=1&&(arch!=2||d>=3);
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
    Worker(const full::Path& history,int q,int evaluation,int n,int style)
        :state(history,full::combined,q,evaluation==1),cache(n),arch(style),eval(evaluation){}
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
        cache.close();return {out,count,cache.c};
    }
};
inline Result solve(const full::Path& path,int d,int q,int e,int m,int slots,int arch=0){
    if(e<0||e>2||arch<0||arch>3||slots<=0)throw std::invalid_argument("contract");
    switch(m){
    case 0:return Worker<0>(path,q,e,slots,arch).execute(d);
    case 1:return Worker<1>(path,q,e,slots,arch).execute(d);
    case 2:return Worker<2>(path,q,e,slots,arch).execute(d);
    case 3:return Worker<3>(path,q,e,slots,arch).execute(d);
    case 4:return Worker<4>(path,q,e,slots,arch).execute(d);
    case 5:return Worker<5>(path,q,e,slots,arch).execute(d);
    case 6:return Worker<6>(path,q,e,slots,arch).execute(d);
    case 7:return Worker<7>(path,q,e,slots,arch).execute(d);
    case 8:return Worker<8>(path,q,e,slots,arch).execute(d);
    case 9:return Worker<9>(path,q,e,slots,arch).execute(d);
    case 10:return Worker<10>(path,q,e,slots,arch).execute(d);
    case 11:return Worker<11>(path,q,e,slots,arch).execute(d);
    case 12:return Worker<12>(path,q,e,slots,arch).execute(d);
    case 13:return Worker<13>(path,q,e,slots,arch).execute(d);
    case 14:return Worker<14>(path,q,e,slots,arch).execute(d);
    case 15:return Worker<15>(path,q,e,slots,arch).execute(d);
    case 16:return Worker<16>(path,q,e,slots,arch).execute(d);
    case 17:return Worker<17>(path,q,e,slots,arch).execute(d);
    case 18:return Worker<18>(path,q,e,slots,arch).execute(d);
    case 19:return Worker<19>(path,q,e,slots,arch).execute(d);
    case 20:return Worker<20>(path,q,e,slots,arch).execute(d);
    case 21:return Worker<21>(path,q,e,slots,arch).execute(d);
    case 22:return Worker<22>(path,q,e,slots,arch).execute(d);
    case 23:return Worker<23>(path,q,e,slots,arch).execute(d);
    case 24:return Worker<24>(path,q,e,slots,arch).execute(d);
    default:throw std::invalid_argument("method");
    }
}
inline int bytes(int m){return !m?0:m<=2?184:m==4?40:m==5||(m>=14&&m<=21)?24:16;}
}
