#include "play.h"
using namespace janus;
using namespace janus::play;
using namespace science;
int main(){
 initialize();
 std::vector<Board> boards;
 std::string s;
 while(std::getline(std::cin,s)){
   auto b=core::parse(s);boards.push_back(b);
   for(int i:{7,8,9,13,14,15,16,17,18,19,20})std::cout<<run14(b,i)<<" ";
   std::cout<<"\n";
 }
 std::cerr<<"bytes "<<sizeof(table14)<<" "<<sizeof(squares14)<<"\n";
 int ids[]={7,8,9,13,14,15,16,17,18,19,20,21,22,23};
 for(int z=0;z<4;z++)for(int j=0;j<14;j++){
   int m=ids[z%2?13-j:j];long long sum=0;
   auto t=Clock::now();
   for(int q=0;q<16;q++)for(auto& b:boards){
    U a=b.bb[0][0],d=b.bb[1][0];
    if(m==21)sum+=pawn14(a,d)-pawn14(__builtin_bswap64(d),__builtin_bswap64(a));
    else if(m==22)sum+=pawnNet14(a,d);
    else if(m==23)sum+=rest14<0,false>(b,core::occ(b))-rest14<1,false>(b,core::occ(b));
    else sum+=run14(b,m);
   }
   std::cerr<<z<<" "<<m<<" "<<boards.size()*16<<" "<<sum<<" "<<std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count()<<"\n";
 }
}
