// Independent of the manager and Python's result/adjudication code.
#include "../../engine/board.h"
#include <iostream>
using namespace core::rules;
int main(){
    core::init();
    std::string line;
    int games=0,moves=0;
    while(std::getline(std::cin,line)){
        std::istringstream in(line);
        History h(core::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"),true);
        std::string expect,m;in>>expect;
        while(in>>m){
            if(h.status().result!=Result::ongoing)return 1;
            h.push(m);
            if(h.key()!=position_key(h.current()))return 2;
            ++moves;
        }
        auto s=h.status();
        std::string actual=s.result==Result::mate?(h.current().side?"1-0":"0-1"):
            (s.result!=Result::ongoing||s.now.fifty||s.now.threefold)?"1/2-1/2":"*";
        if(actual!=expect){std::cerr<<games<<' '<<expect<<" vs "<<actual<<' '<<core::fen(h.current());return 3;}
        ++games;
    }
    std::cout<<"independent rules games "<<games<<" legal plies "<<moves<<"\n";
}
