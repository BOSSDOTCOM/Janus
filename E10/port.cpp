#include "../engine/compact.h"
#include <iostream>
#include "../engine/proof.h"
int main(){
    using namespace janus;
    initialize();
    std::string line,id;
    int d,e;
    std::cerr<<"bytes "<<sizeof(compact_proof::detail::Slot)<<' '<<sizeof(compact_proof::detail::Worker)<<' '<<sizeof(proof::detail::Worker)<<'\n';
    while(std::cin>>id>>d>>e){
        std::getline(std::cin,line);
        std::istringstream seq(line);
        auto p=full::start(core::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"));
        std::string move;
        while(seq>>move)full::append(p,core::rules::parse_move(p.back().b,move));
        auto z=compact_proof::solve(p,d,1,e);
        std::cout<<id<<' '<<z.answer.value<<' '<<z.visits<<' ';
        for(int i=0;i<z.answer.line.length;i++)std::cout<<z.answer.line.moves[i]<<'.';
        std::cout<<'\n';
    }
}
