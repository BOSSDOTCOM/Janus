#include "../../engine/board.h"
#include <iostream>
#include <fstream>
int main(){
    core::init();
    for(auto arm:{"train","dev","balanced","test","replica"}){
        std::ifstream file(std::string(arm)+".txt");
        std::string group,id,fen,moves;
        int rows=0,plies=0;
        while(std::getline(file,group,'|')){
            std::getline(file,id,'|');
            std::getline(file,fen,'|');
            std::getline(file,moves);
            auto b=core::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1");
            std::istringstream m(moves);std::string uci;
            while(m>>uci){
                b=core::play(b,core::rules::parse_move(b,uci));
                ++plies;
            }
            if(core::fen(b)!=fen)throw std::runtime_error(id);
            ++rows;
        }
        if(!rows)throw std::runtime_error(arm);
        std::cout<<arm<<' '<<rows<<" roots "<<plies<<" legal plies\n";
    }
}
