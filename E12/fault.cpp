// Intentionally invalid engine, test-only.
#include <string>
#include <iostream>
int main(){
    std::string s;
    while(std::getline(std::cin,s)){
        if(s=="uci")std::cout<<"id name Fault\nuciok"<<std::endl;
        if(s=="isready")std::cout<<"readyok"<<std::endl;
        if(s.starts_with("go"))std::cout<<"bestmove a1a1"<<std::endl;
        if(s=="quit")break;
    }
}
