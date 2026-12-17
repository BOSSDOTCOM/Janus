#include "worker.h"
#include "routes.inc"
using namespace experiment;
void extra(){
 auto root=core::parse(e8::initial);
 for(int n=0;n<600;n++){
    Bank11<17> store(17);
    auto& x=store.at(12);need(!x.w[5],"stale");
    x.w[5]=100;if(n%7==0)store.at(7).w[0]=212;
 }
 auto hist=full::start(root);
 for(int d:{8,9,10}){
    Board b=core::parse("8/8/8/8/8/4k3/7P/4K3 w - - 0 1");
    auto g=full::start(b);
    auto a=Subject<12>(g,1,0,1024,0).execute(d);
    auto c=Subject<18>(g,1,0,1024,0).execute(d);
    need(a.answer.value==c.answer.value,"deep");
    cout<<d<<" strict,normalized,score "<<a.visits<<" "<<c.visits<<" "<<c.answer.value<<"\n";
 }
 bool caught=false;
 try{Subject<5>(hist,1,0,1024,0).execute(8);}catch(std::invalid_argument&){caught=true;}
 need(caught,"depth guard");
}
int main(){
 initialize();routes();extra();
 cout<<"PASS legal pairs "<<pairs11<<" comparisons "<<checks11<<" certificates "<<meters.cert<<" overflow "<<meters.overflow<<"\n";
}
