#include "../E10/games.h"
namespace mem{
int plan;
struct Stats{
 U n,empty,meta,unused,same,risky,cross,failed,moves,shared,swaps,evict,repeat,useless,dead,replaced,halfDiff,epDiff,otherDiff,suffix,prefix[7],add[10];
};
Stats meter11[9][9][2];
template<int M> struct Census{
 Counts c{};
 struct Data{Mini r{};Board b{};int serial=0;};
 std::vector<Data> data;
 int first[10]{},serial=0;
 Census(int n):data(n){}
 void close(){}
 bool inspect(const Board& root,const Board& b,const H* tr,int p,int d,int q,U h,bool w,bool answer){
  auto& z=data[h%1024];auto& r=z.r;auto& s=meter11[p][d][w];s.n++;
  if(!w){first[p]=z.serial;s.unused+=!answer;}
  else {
   s.repeat+=first[p]==z.serial;
   s.replaced+=first[p]!=z.serial;
   U kept=0;for(int a=0;a<2;a++)for(int i=0;i<6;i++)kept|=root.bb[a][i]&b.bb[a][i];
   s.add[std::popcount(core::occ(b)^kept)]++;
  }
  if(!remaining<24>(r)){s.empty++;return false;}
  if constexpr(M==1){
    bool ok=(d==remaining<24>(r))&&((r.w[5]>=32768?6:r.w[5]&7)==p);
    if(!ok){s.meta++;return false;}
    if(z.b!=b){s.failed++;return false;}
  }else{
    if(p==6?r.w[5]<32768:r.w[5]!=(((h>>55)<<6)|(d<<3)|p)){s.meta++;return false;}
  }
  int j=0;while(j<p&&(r.w[j]&32767)==tr[j])j++;
  if(j==p){s.same++;return true;}
  if(!safe(b,d,q)){s.risky++;return false;}
  s.useless+=!answer;
  if constexpr(M==24){
   s.moves+=p;s.shared+=j;s.prefix[j]++;
   if(compatible<24>(r,root,b,tr,p,d,q,h)!=2){if(z.b==b)abort();s.halfDiff+=z.b.half!=b.half;s.epDiff+=z.b.ep!=b.ep;s.otherDiff+=z.b.half==b.half&&z.b.ep==b.ep;s.failed++;return false;}
  }
  if(z.b!=b)abort();
  s.suffix+=(p-j==3 && (r.w[p-1]&32767)==tr[j] && r.w[j]==tr[p-1] && r.w[j+1]==tr[j+1]);s.cross++;s.dead+=!answer;
  int diff=0;for(int i=0;i<p;i++)diff+=(r.w[i]&32767)!=tr[i];
  s.swaps+=diff==2;
  return true;
 }
 bool get(const Board& root,const Board& b,const H* tr,int p,int d,int q,U h,int a,int beta,U,int&v){
  auto& r=data[h%1024].r;
  bool ans=r.upper<=a||r.lower>=beta;
  if(!inspect(root,b,tr,p,d,q,h,0,ans)||!ans)return false;
  v=r.upper<=a?r.upper:r.lower;return true;
 }
 void put(const Board& root,const Board& b,const H* tr,int p,int d,int q,U h,int a,int beta,int v,bool exact,U,U){
  auto& z=data[h%1024];auto& r=z.r;
  if(!inspect(root,b,tr,p,d,q,h,1,true)){
    meter11[p][d][1].evict+=remaining<24>(r)>0;
    write<24>(r,b,tr,p,d,q,h);z.b=b;r.lower=-32000;r.upper=32000;
  }
  z.serial=++serial;
  if(exact||v>a)r.lower=std::max<int>(r.lower,v);
  if(exact||v<beta)r.upper=std::min<int>(r.upper,v);
 }
};
}
