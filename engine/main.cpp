// Bounded kernel driver. No interactive protocol or game adjudication.
#include "deferred.h"
#include <iostream>
int main(int argc,char** argv) try {
    if(argc<2) {
        std::cerr<<"usage: janus \"six-field standard FEN\" [legal-uci-move ...]\n";
        return 2;
    }
    janus::initialize();
    core::rules::History game(core::parse(argv[1]));
    for(int i=2;i<argc;i++)game.push(argv[i]);
    const auto& b=game.current();
    core::Move moves[256];
    auto r=janus::tactical(b,4);
    std::cout<<core::fen(b)<<"\nlegal "<<core::generate(b,moves)<<" check "<<core::in_check(b)
             <<" occurrences_observed "<<game.occurrences()<<"\nfinite_q4 "<<r.score
             <<" nodes "<<r.nodes<<" cutoffs "<<r.cuts<<" evaluations "<<r.evals<<"\n";
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<"\n";return 1;
}
