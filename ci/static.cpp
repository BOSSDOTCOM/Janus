// SPDX-License-Identifier: GPL-3.0-only
#include "net.h"
int main(int argc, char** argv) {
    if(argc != 2) return 2;
    janus::initialize();
    static neuro::Net<64,1> net;
    net.load(argv[1]);
    std::string row;
    while(std::getline(std::cin,row)) {
        auto b=core::parse(row.substr(row.rfind('|')+1));
        neuro::Net<64,1>::State state;
        net.refresh(b,state);
        int result=net.score(state,b.side);
        if(result!=net.scalar(b,state)) return 1;
        std::cout<<result<<'\n';
    }
    return 0;
}

