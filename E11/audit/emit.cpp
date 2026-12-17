#include "bank.h"
using namespace experiment;
using namespace std;
int main(){
 initialize();
 for(string a:{"test","replica"})for(auto& g:e8::read(a)){
   auto& path=g.path;
   for(int p=1;p<=6&&int(path.size())>p;p++){
     auto& b=path.back().b;
     auto& root=path[path.size()-1-p].b;
     Mini x{};
     if(!delta(x,root,b,retained(root,b),p,1,1))continue;
     cout<<core::fen(root)<<'|';
     for(int j=int(path.size())-p;j<int(path.size());j++){
       auto& board=path[j-1].b;
       Move moves[256];int n=core::generate(board,moves);
       for(int i=0;i<n;i++){
         auto m=moves[i];if(core::play(board,m)!=path[j].b)continue;
         if(j>int(path.size())-p)cout<<' ';
         for(int s:{m.from,m.to})cout<<char('a'+s%8)<<char('1'+s/8);
         if(m.promo)cout<<" nbrq"[m.promo];
         break;
       }
     }
     cout<<'|'<<p<<"|1|";
     for(auto c:std::bit_cast<array<unsigned char,12>>(x.w))cout<<"0123456789abcdef"[c>>4]<<"0123456789abcdef"[c%16];
     cout<<'\n';
   }
 }
}
