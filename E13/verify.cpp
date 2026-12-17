#include "play.h"
using namespace janus;
using namespace janus::play;
int main(){
    initialize();
    std::vector<Board> boards;
    std::string line;
    while(std::getline(std::cin,line)){
        Board b=core::parse(line);boards.push_back(b);
        if(evaluate(b)!=science::value(b,1)||full::positional(b)!=science::value(b,7))return 1;
        for(int i=0;i<=12;i++)std::cout<<science::value(b,i)<<" ";
        std::cout<<"\n";
    }
    if(boards.empty())return 1;
    for(int z=0;z<5;z++)for(int m=7;m<=12;m++){
        int id=z%2?19-m:m;
        long long sum=0;
        auto a=Clock::now();
        for(int j=0;j<256;j++)for(auto& b:boards)sum+=science::value(b,id);
        auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-a).count();
        std::cerr<<z<<" "<<id<<" "<<boards.size()*256<<" "<<sum<<" "<<ns<<"\n";
    }
}
