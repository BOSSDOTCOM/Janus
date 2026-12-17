#include "../E7/experiment.h"
using namespace e7;
int main(){
 initialize();
 auto games=read("train");
 cout<<"game,d,method,value,key,n,first,cuts,exchanges,evals,generated,ns\n";
 for(int d:{4,5,6}){
   int i=0;
   for(auto& g:games){
    if(++i>(d==4?1024:d==5?256:32))break;
    int score=99999;
    for(int p:{Skip,Buy,Exchange,CombinedSEE,Capture,Principal,Hash,Kills,Hist}){
     if(p>=Capture&&p<=Hist&&p!=Exchange&&(d>4||i>256))continue;
     int f=p>=Skip?combined:p==Exchange?combined|see:strategies[p];
     auto t=clock_ns();
     Search s(g.path,f);
     for(int j=1;j<d;j++)if(j!=d-1||(p!=Skip&&p!=Exchange))s.search(j);
     Report r;r.answer=s.search(d);
     auto duration=clock_ns()-t;
     if(score==99999)score=r.answer.value;
     need(r.answer.value==score,"anchor");verify(g.path,r);
     auto a=s.stats;
     cout<<g.id<<','<<d<<','<<(p==Exchange?"hard":names[p])<<','<<score<<','<<head(r.answer)<<','<<a.nodes<<','<<a.first<<','<<a.cuts<<','<<a.exchanges<<','<<a.evals<<','<<a.generated<<','<<duration<<'\n';
    }
   }
   cout.flush();
 }
}
