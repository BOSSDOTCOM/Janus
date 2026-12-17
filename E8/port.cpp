#include "../out/guarded/search.h"
#include <iostream>
using namespace janus;
int main(){
    initialize();
    int d,e;
    std::string id,line;
    while(std::cin>>id>>d>>e){
        std::getline(std::cin,line);
        std::istringstream moves(line);
        auto path=full::start(core::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"));
        std::string uci;
        while(moves>>uci)full::append(path,core::rules::parse_move(path.back().b,uci));
        full::Search s(path,full::combined,1,e);
        for(int j=1;j<=d-2;j++)s.search(j);
        auto a=s.search(d);
        std::cout<<id<<' '<<a.value<<' '<<s.stats.nodes<<' ';
        for(int j=0;j<a.line.length;j++)std::cout<<a.line.moves[j]<<'.';
        std::cout<<'\n';
    }
}
