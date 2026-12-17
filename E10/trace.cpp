#include "input.h"
using namespace e8;
int main(){
    initialize();
    auto games=read("oldtest");
    for(int i=0;i<16;i++){
        auto& g=games[i];
        cout<<"G "<<g.id<<'\n';
        auto r=mem::solve(g.path,5,1,0,1,1024);
        cout<<"F "<<r.visits<<" "<<r.c.used<<" "<<r.c.stores<<" "<<r.c.older<<"\n";
    }
}
