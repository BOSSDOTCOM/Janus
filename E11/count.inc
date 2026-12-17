using namespace e8;
using namespace mem;
int main(){
 initialize();
 cout<<"arm,i,game,men,check,D,plan,m,visits,value,p,d,w,n,empty,meta,unused,same,risky,cross,fail,moves,shared,two,evict,repeat,useless,dead,replaced,halfDiff,epDiff,otherDiff,suffix";
 for(int i=0;i<7;i++)cout<<",j"<<i;
 for(int i=0;i<10;i++)cout<<",a"<<i;
 cout<<'\n';
 for(auto a:{"test","replica"}){
  auto gs=read(string("../../E10/data/")+a);
  for(int D:{4,5,6,7})for(int i=0;i<(D==7?3:32);i++){
   auto& g=gs[i];auto& b=g.path.back().b;
   for(plan=0;plan<((D==5||D==6)&&i<8?3:1);plan++)for(int m:{24,1}){
    if(m==1&&plan)continue;
    memset(meter11,0,sizeof(meter11));
    auto z=m==1?Measured<1>(g.path,1,0,1024,0).execute(D):Measured<24>(g.path,1,0,1024,0).execute(D);
    for(int p=1;p<D;p++)for(int d=1;d<=D-p;d++)for(int w:{0,1}){
     auto&s=meter11[p][d][w];if(!s.n)continue;
     cout<<a<<','<<i<<','<<g.id<<','<<popcount(core::occ(b))<<','<<bool(core::checkers(b))<<','<<D<<','<<plan<<','<<m<<','<<z.visits<<','<<z.answer.value<<','<<p<<','<<d<<','<<w;
     for(U u:{s.n,s.empty,s.meta,s.unused,s.same,s.risky,s.cross,s.failed,s.moves,s.shared,s.swaps,s.evict,s.repeat,s.useless,s.dead,s.replaced,s.halfDiff,s.epDiff,s.otherDiff,s.suffix})cout<<','<<u;
     for(U u:s.prefix)cout<<','<<u;for(U u:s.add)cout<<','<<u;
     cout<<'\n';
    }
   }
  }
 }
}
