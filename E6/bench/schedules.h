#pragma once
#include <vector>
#include <cstdint>
#include <stdexcept>
#include <algorithm>
struct Count{
    long long lists=0,full=0,witness=0,witness_max=0,witness_work=0,geom=0,king=0,slides=0,emit=0,
    pseudo=0,validate=0,rejected=0,scoring=0,ordered=0,picks=0,played=0,writes=0,proofs=0,probe=0,
    success=0,hits=0,eval_calls=0,stand_moves=0,stages=0,discarded=0,cutfirst=0,rechecks=0,legal_validated=0;
};
#ifdef MARK
inline Count ct;
inline bool witnessMode;
inline long long effort;
inline void beginStage(int x){
    ct.lists+=x==1;ct.full+=x==0;ct.witness+=x==2;
    witnessMode=x==2;effort=ct.geom+ct.slides+ct.king;
}
inline void endStage(){
    if(witnessMode){
        auto n=ct.geom+ct.slides+ct.king-effort;
        ct.witness_work+=n;ct.witness_max=std::max(ct.witness_max,n);
    }
}
#define COUNT(x) (++ct.x)
#define CORE_GEN_STAGE(x) beginStage(x)
#define CORE_END_GEN() endStage()
#define CORE_GEN_EMIT(a,b,c,d) (++ct.emit,++ct.writes)
#define CORE_TEST(n) (ct.geom+=(n))
#define CORE_KING_TEST() (++ct.king)
#define CORE_SLIDE(f,s) (++ct.slides)
#else
#define COUNT(x) ((void)0)
#endif
#include "../../engine/tactical.h"
#include "derived.h"
namespace lab{
using namespace janus;
enum Method {Eager,Reuse,Late,Hand,First,Auto,Cache,Select,Hybrid,Stage,Defer,Oracle,Prefix,Dup,Total};
constexpr const char* names[]={"eager","reuse","late","hand","first","auto","cache","select","hybrid","stage","defer","oracle","prefix","duplicate"};
struct Tape{int state;std::vector<Move> moves;};
inline const Tape* tape;
inline U conventional(int k){
    // A file push stays between a king and any possible pinner on its file.
    U unsafe=core::relevant(1,k)|(core::relevant(0,k)&(255ull<<(k&56)));
    return ~(unsafe|(1ull<<k))&0x00ffffffffffff00ull;
}
inline int score(const Board& b){COUNT(eval_calls);return evaluate(b);}
template<int M> bool proof(const Board& b,U checks,U& hint){
    COUNT(proofs);
    if constexpr(M!=Late){
        if(!checks){
            int c=b.side,k=std::countr_zero(b.bb[c][5]);
            U safe=M==Hand?conventional(k):derived::safe[c][k];
            U empty=~core::occ(b);
            U candidates=b.bb[c][0]&(c?empty<<8:empty>>8);
            COUNT(probe);
            if constexpr(M==Cache){
                if(hint&candidates&safe){COUNT(hits);return true;}
            }
            U witness=candidates&safe;
            if(witness){
                if constexpr(M==Cache)hint=witness&-witness;
                COUNT(success);return true;
            }
        }
    }
    return core::exists_known(b,checks);
}
// Narrow pseudo-legal producer. Checked boards always use the legal evasion list.
// A promotion is worth >=320 and can interleave with captures. Put ALL
// promotions in the first band and use a strict split at 320 (pawn victims last).
inline int pseudo(const Board& b,Move* ms,int band){
    using namespace core::geometry;
    COUNT(stages);
    int n=0,c=b.side;
    U o=core::occ(b),them=b.colors[1-c];auto e=b.bb[1-c];
    auto add=[&](int s,int t,int p,int promotion,int victim,int special){
        if(n>=256)throw std::length_error("pseudo buffer");
        ms[n++]={s,t,promotion,victim!=6,(unsigned char)p,(unsigned char)victim,(unsigned char)special};
        COUNT(pseudo);COUNT(writes);
    };
    U targets=band==1?(them&~e[0]):band==2?e[0]:them;
    for(int p=0;p<6;p++){
        U src=b.bb[c][p];
        while(src){
            int s=take(src);
            bool prom=!p&&s/8==(c?1:6);
            if(prom&&band==2)continue;
            U dst=(p==0?pawn[c][s]:p==1?knight[s]:p==5?king[s]:
                 p==2?core::slide(1,s,o):p==3?core::slide(0,s,o):
                 core::slide(0,s,o)|core::slide(1,s,o))&(prom?them:targets);
            if(prom)dst|=sq(s+(c?-8:8))&~o;
            while(dst){
                int t=take(dst);int v=them&sq(t)?target_type(e,sq(t)):6;
                if(prom)for(int j=1;j<=4;j++)add(s,t,p,j,v,0);
                else add(s,t,p,0,v,0);
            }
            if(!p&&band!=1&&b.ep>=0&&(pawn[c][s]&sq(b.ep)))add(s,b.ep,0,0,0,1);
        }
    }
    return n;
}
template<int M> struct Plan:Legal{
    bool deferred=false,low=false;
    template<class O> int prepare(const Board& b,U checks,int left,int hi,int& ev,U& hint,int id,O& obs){
        if constexpr(M==Eager||M==First){
            if constexpr(M==First){
                if(left){
                    int all=core::generate_known(b,ms,false,checks);
                    if(!all)return checks?1:2;
                    for(int i=0;i<all;i++)if(checks||ms[i].capture||ms[i].promo){ms[n++]=ms[i];obs.wrote(1);}
                }else{
                    COUNT(proofs);
                    if(!core::exists_known(b,checks))return checks?1:2;
                }
            }else{
                if(left){COUNT(rechecks);n=core::generate(b,ms,true);}
                if(!n){
                    if(left&&checks)return 1;
                    COUNT(proofs);COUNT(rechecks);
                    if(!core::has_legal(b))return checks?1:2;
                }
            }
            if(!left||!checks)ev=score(b);
            if(left&&(checks||ev<hi))order(ms,n,obs);
            return 0;
        }
        if constexpr(M==Oracle||M==Prefix){
            if(tape[id].state)return tape[id].state;
            if(!left||!checks)ev=score(b);
            if(!left||(!checks&&ev>=hi))return 0;
            if constexpr(M==Prefix){
                for(auto m:tape[id].moves){ms[n++]=m;obs.wrote(1);}
            }else{n=core::generate_known(b,ms,true,checks);order(ms,n,obs);}
            return 0;
        }
        const bool wantEval=M==Auto?derived::eval(checks,!left):(!left||!checks);
        int value=wantEval?score(b):unused;
        bool open=M==Auto?derived::open(checks,!left,value>=hi):left&&(checks||value<hi);
        if constexpr(M==Stage||M==Defer){
            if(open&&!checks){
                // An unvalidated pseudo list cannot certify non-stalemate.
                if(!proof<M>(b,checks,hint))return 2;
                ev=value;deferred=true;low=M==Stage;
                n=pseudo(b,ms,low?1:0);return 0;
            }
        }
        if(open)n=core::generate_known(b,ms,true,checks);
        if(!n){
            if(open&&checks)return 1;
            if(!proof<M>(b,checks,hint))return checks?1:2;
        }
        ev=value;
        if constexpr(M!=Select&&M!=Hybrid)if(open)order(ms,n,obs);
        return 0;
    }
    template<class O> bool next(const Board& b,Move& m,O& obs){
        for(;;){
            if constexpr(M==Stage)if(at==n&&low){n=pseudo(b,ms,2);at=0;low=false;}
            if(at==n)return false;
            bool pick=M==Select||(M==Hybrid&&!at)||deferred;
            if(pick){
                int x=at;
                for(int i=at+1;i<n;i++){
                    obs.scored();obs.scored();
                    if(rank_of(ms[i])<rank_of(ms[x]))x=i;
                }
                if(at!=x){std::swap(ms[x],ms[at]);obs.wrote(2);}
            }
            if constexpr(M==Hybrid)if(at==1)order(ms+1,n-1,obs);
            m=ms[at++];
            if(deferred){
                COUNT(validate);
                Board z=core::play(b,m);
                if(core::geometry::attackers(z,z.side,std::countr_zero(z.bb[b.side][5]),core::occ(z))){
                    COUNT(rejected);continue;
                }
                COUNT(legal_validated);
            }
            return true;
        }
    }
};
template<int M> using Provider=std::conditional_t<M==Reuse,Legal,Plan<M>>;
}
