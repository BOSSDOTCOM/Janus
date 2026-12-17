// Janus bounded full-search driver. The given FEN starts the known history.
#include "search.h"
#include <iostream>

int main(int argc,char** argv) try {
    using namespace janus;
    if(argc<3 || std::string(argv[1]).size()!=1 || argv[1][0]<'1' || argv[1][0]>'6'){
        std::cerr<<"usage: janus-full DEPTH(1..6) \"six-field FEN\" [legal-uci-move ...]\n";
        return 2;
    }
    initialize();
    const int depth=argv[1][0]-'0';
    auto played=full::start(core::parse(argv[2]));
    for(int i=3;i<argc;i++)
        full::append(played,core::rules::parse_move(played.back().b,argv[i]));
    full::Search job(played);
    for(int i=1;i<=depth-2;++i)job.search(i);
    auto a=job.search(depth);
    auto board=played.back().b;
    std::cout<<"score "<<a.value<<" visits "<<job.stats.nodes<<" pv";
    for(int i=0;i<a.line.length;i++){
        int k=a.line.moves[i];
        auto m=core::rules::legal_move(board,k/512,k/8%64,k%8);
        std::cout<<' ';
        for(int s:{m.from,m.to})std::cout<<char('a'+s%8)<<char('1'+s/8);
        if(m.promo)std::cout<<" nbrq"[m.promo];
        board=core::play(board,m);
    }
    std::cout<<"\n";
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<"\n";
    return 1;
}
