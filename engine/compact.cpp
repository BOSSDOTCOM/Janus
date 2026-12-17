#include "compact.h"
#include <iostream>
int main(int argc,char** argv)try{
    using namespace janus;
    if(argc<3||std::string(argv[1]).size()!=1||argv[1][0]<'1'||argv[1][0]>'7')
        throw std::invalid_argument("janus-compact DEPTH(1..7) \"initial FEN\" [legal UCI moves...]");
    initialize();
    auto game=full::start(core::parse(argv[2]));
    for(int i=3;i<argc;i++)full::append(game,core::rules::parse_move(game.back().b,argv[i]));
    const auto result=compact_proof::solve(game,argv[1][0]-'0');
    std::cout<<"score "<<result.answer.value<<" visits "<<result.visits<<" pv";
    Board board=game.back().b;
    const auto& line=result.answer.line;
    for(int i=0;i<line.length;i++){
        const int k=line.moves[i];
        const auto m=core::rules::legal_move(board,k/512,(k/8)%64,k%8);
        std::cout<<' ';
        for(int sq:{m.from,m.to})std::cout<<char('a'+sq%8)<<char('1'+sq/8);
        if(m.promo)std::cout<<" nbrq"[m.promo];
        board=core::play(board,m);
    }
    std::cout<<'\n';
}catch(std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
