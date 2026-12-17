#pragma once
#include "tactical.h"

namespace janus {
// Optional simple provider. Only the finite-depth search contract is supported.
// Speculative evaluation has no semantic effect on a terminal. Never assume that
// a checked position has an evasion or a quiet position has a legal move.
struct Deferred : Legal {
    template<class O>
    int prepare(const Board& b,U checks,int left,int beta,int& ev,U&,int,O& observer) {
        const int score=(!left || !checks) ? evaluate(b) : unused;
        const bool demand=left && (checks || score<beta);
        if(demand)n=core::generate_known(b,ms,true,checks);
        if(!n) {
            if(demand && checks)return 1;
            observer.terminalProbe();
            if(!core::exists_known(b,checks))return checks?1:2;
        }
        ev=score;
        if(demand)order(ms,n,observer);
        return 0;
    }
};
inline Result delayed(const Board& board,int depth,int lo=-infinity,int hi=infinity) {
    Silent observer;
    return run<Deferred>(board,depth,lo,hi,observer);
}
}
