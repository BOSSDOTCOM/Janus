// Separate after-trial segmentation. No estimates are subtracted from registered clocks.
#define NOMINMAX
#include <windows.h>
#include "worker.h"
#include <optional>
using namespace e8;
template<int M>void one(const std::string& a,const Game& g,int pass){
 using T=std::conditional_t<M==90,proof::detail::Worker,std::conditional_t<M==91,compact_proof::detail::Worker,experiment::Subject<M>>>;
 std::optional<T> solver;
 auto t=clock_ns();
 if constexpr(M>=90)solver.emplace(g.path,1,0);else solver.emplace(g.path,1,0,1024,0);
 auto u=clock_ns();
 auto z=solver->execute(6);
 auto v=clock_ns();
 solver.reset();
 auto w=clock_ns();
 std::cout<<a<<','<<pass<<','<<M<<','<<g.id<<','<<z.visits<<','<<z.answer.value<<','<<u-t<<','<<v-u<<','<<w-v<<'\n';
}
int main(){
 initialize();need(SetThreadAffinityMask(GetCurrentThread(),16),"cpu");
 cout<<"arm,pass,m,game,n,value,setup,execute,destroy\n";
 for(string a:{"test","replica"}){
  auto games=read(a);
  for(int pass=0;pass<=2;pass++)for(int k=0;k<(pass?8:1);k++){
   auto& g=games[k];
   if(pass==2){one<17>(a,g,pass);one<16>(a,g,pass);one<5>(a,g,pass);one<15>(a,g,pass);one<91>(a,g,pass);one<90>(a,g,pass);}
   else{one<90>(a,g,pass);one<91>(a,g,pass);one<15>(a,g,pass);one<5>(a,g,pass);one<16>(a,g,pass);one<17>(a,g,pass);}
  }
 }
}
