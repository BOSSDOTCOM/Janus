// Exercise a warmed D2 Q0 table with valid but intentionally poor leading hints.
#include <iostream>
#include <fstream>
#include <sstream>
#include <memory>
#include "search.h"
using namespace janus;
using namespace janus::full;
int main(){
    initialize();
    std::ifstream input("../../E7/data/reference.txt");
    std::string row;
    int record=0;
    while(getline(input,row)){
        ++record;
        auto i=row.find('|'),j=row.find('|',i+1);
        auto path=start(core::parse(row.substr(0,i)));
        std::istringstream list(row.substr(i+1,j-i-1));
        for(std::string u;list>>u;)append(path,core::rules::parse_move(path.back().b,u));
        Move moves[256];
        auto b=path.back().b;
        int n=core::generate(b,moves);
        for(int k=0;k<n;k++){
            auto p=std::make_unique<Search>(path,combined,0,0);
            p->mode=15;p->policy=71;
            auto f=p->search(2);
            if(f.line.length!=2)continue;
            p->previous.length=1;p->previous.moves[0]=key(moves[k]);
            auto g=p->search(2);
            if(f.value!=g.value||g.line.length<2){
                auto c=core::play(b,core::rules::legal_move(b,g.line.moves[0]/512,(g.line.moves[0]/8)%64,g.line.moves[0]%8));
                if(core::has_legal(c)&&!core::rules::insufficient(c)&&c.half<100){
                    std::cout<<"REJECT record "<<record<<" key "<<key(moves[k])<<" value "<<f.value<<" old "<<f.line.moves[0]<<' '<<f.line.moves[1]<<" new "<<g.value<<" length "<<g.line.length<<" first "<<g.line.moves[0]<<"\n";
                    return 1;
                }
            }
        }
        if(record==5)break;
    }
    std::cout<<"PASS warm D2 Q0 misleading hints\n";
}
