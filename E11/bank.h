#pragma once
#include "../E10/games.h"
#include "../engine/compact.h"
#include <immintrin.h>
namespace experiment{
using namespace mem;
using full::Frame;
#include "derived.h"
inline U retained(const Board& r,const Board& b){
 U k=0;for(int c=0;c<2;c++)for(int i=0;i<6;i++)k|=r.bb[c][i]&b.bb[c][i];return k;
}
inline unsigned compress(U k,U mask){
#ifdef __BMI2__
 return _pext_u64(k,mask);
#else
 unsigned z=0,i=1;while(mask){if(k&(mask&-mask))z|=i;i<<=1;mask&=mask-1;}return z;
#endif
}
inline bool delta(Mini& x,const Board& root,const Board& b,U kept,int p,int d,int q){
 if(!safe(b,d,q)||std::popcount(core::occ(root))>32)return false;
 U a=core::occ(b)^kept;if(std::popcount(a)>5)return false;
 unsigned mask=compress(kept,core::occ(root));
 U code=(U(1)<<50)-1;
 while(a){
   int t=core::geometry::take(a);U bit=U(1)<<t;
   int c=bool(b.colors[1]&bit);
   int k=b.bb[c][5]&bit?5:core::geometry::target_type(b.bb[c],bit);
   code=((code<<10)|((c*6+k)*64+t))&((U(1)<<50)-1);
 }
 unsigned ctx=(p-1)*(14-p)/2+(d-1);
 unsigned meta=ctx*256+b.rights*16+(b.ep<0?b.half:7+(b.ep&7));
 code|=(U(meta)<<50)|(U(mask>>31)<<63);
 x.w[0]=32768|(mask&32767);x.w[1]=mask>>15;
 std::memcpy(x.w+2,&code,8);
 return true;
}
inline U advance(U kept,const Board& root,const Board& child,Move m,int us){
 if(m.special==2)return retained(root,child);
 U dst=U(1)<<m.to;
 kept&=~((U(1)<<m.from)|dst);
 if(m.special==1)kept&=~(U(1)<<(m.to^8));
 return kept|(root.bb[us][m.promo?m.promo:m.piece]&dst);
}
template<bool Auto>inline bool certificate(const Frame* f,const H* t,const Mini& x,int j,int p){
 if(p>5||p-j!=3||x.w[j]!=t[j+2]||x.w[j+1]!=t[j+1]||x.w[j+2]!=t[j])return false;
 if(f[j].b.ep>=0)return false;
 int e[6];
 for(int k=0;k<3;k++){
    int move=t[j+k],s=move>>9,d=(move>>3)&63;
    if(std::abs(d-s)==16||std::abs(d-s)==2)return false;
    e[2*k]=s;e[2*k+1]=d;
 }
 if constexpr(Auto)return generated(e);
 U mask=0;for(int a:e)mask|=U(1)<<a;
 return std::popcount(mask)==6;
}
inline Plane deepPlane(const Board& b,const H* t,int p,int d,int q,bool norm=false){
 Plane x{};
 if(!safe(b,d,q)){std::memcpy(x.bits,t,p*2);x.meta=256;}
 else{x=planes(b,t,1,1,0);x.meta=(b.rights<<9)|(((norm?core::rules::effective_ep(b):b.ep)+1)<<13)|((norm?0:b.half)<<20);}
 x.meta|=p|(d<<4);return x;
}
template<int M>using Entry=std::conditional_t<M==1,Big,std::conditional_t<M==6||M==12||M==18,Plane,Mini>>;
template<int M>struct Storage{
 using E=Entry<M>;std::vector<E> a;
 explicit Storage(int n):a(M?n:0){}
 E& at(U h){return a[h%a.size()];}
};
template<>struct Storage<16>{
 static inline thread_local std::vector<Mini> a;
 explicit Storage(int n){a.assign(n,{});}
 Mini& at(U h){return a[h%a.size()];}
};
template<>struct Storage<17>{
 static inline thread_local std::vector<Mini> a;
 static inline thread_local std::vector<unsigned char> gen;
 static inline thread_local unsigned char epoch=0;
 explicit Storage(int n){
  if(int(a.size())!=n||int(gen.size())!=n){a.resize(n);gen.assign(n,0);}
  if(++epoch==0){std::fill(gen.begin(),gen.end(),0);epoch=1;}
 }
 Mini& at(U h){
  int i=h%a.size();
  if(gen[i]!=epoch){a[i]={};gen[i]=epoch;}
  return a[i];
 }
};
#ifdef FAST10
#define NOTE(x)
#else
#define NOTE(x) x
#endif
struct Metrics{U replay=0,steps=0,cert=0,packed=0,overflow=0,history=0,hit=0,hash=0;};
inline thread_local Metrics meters;
struct None{};
template<int M>struct Bank11:Storage<M>{
 using E=Entry<M>;
 using Storage<M>::at;
 [[no_unique_address]] std::conditional_t<M==8,std::array<U,full::maxply+1>,None> kept;
 explicit Bank11(int n):Storage<M>(n){}
 static constexpr bool clockTag=M==5||M==9||M==10||M==13||M==16||M==17;
 static H tag(const Board& b,int p,int d,U h){
   if constexpr(clockTag)return p|(d<<3)|(std::min(7,b.half)<<6)|((b.ep>=0)<<9)|((h>>59)<<10);
   return ((h>>55)<<6)|(d<<3)|p;
 }
 bool good(const E& x,const Frame* f,const H* t,int p,int d,int q,U h){
  auto& b=f[p].b;
  if constexpr(M==1)return compatible<1>(x,f[0].b,b,t,p,d,q,h);
  else if constexpr(M==6)return compatible<4>(x,f[0].b,b,t,p,d,q,h);
  else if constexpr(M==12||M==18){
   if((x.meta&255)!=unsigned(p|(d<<4)))return false;
   auto y=deepPlane(b,t,p,d,q,M==18);return y.meta==x.meta&&!std::memcmp(x.bits,y.bits,32);
  }else{
   if constexpr(M==7||M==8){
    if(x.w[0]&32768){
     Mini y;U k;if constexpr(M==8)k=kept[p];else k=retained(f[0].b,b);
     return delta(y,f[0].b,b,k,p,d,q)&&!std::memcmp(x.w,y.w,12);
    }
   }
   H tmp[6];const H* w=x.w;
   if constexpr(M==11||M==19){
    if(!plausible(w,p,d,h))return false;
    for(int i=0;i<p;i++)tmp[i]=decode(w[i]);w=tmp;
   }else if(p==6){
    if(x.w[5]<32768)return false;
    std::copy_n(w,6,tmp);tmp[5]&=32767;w=tmp;
   }else if(w[5]!=tag(b,p,d,h))return false;
   int j=0;while(j<p&&t[j]==w[j])++j;
   if(j==p)return true;
   if(!safe(b,d,q))return false;
   if constexpr(M==9||M==10)if(certificate<M==9>(f,t,x,j,p)){
    NOTE(meters.cert++;)return true;
   }
   int i=M==2||M==3||M==13||M==14?0:j;
   NOTE(meters.replay++;meters.steps+=p-i;)
   if constexpr(M==14){
    auto duplicate=recover(f[i].b,w+i,p-i);
    asm volatile(""::"m"(duplicate):"memory");
   }
   if constexpr(M==15||M==19||M==20||M==21){
    auto old=recover(f[i].b,w+i,p-i);
    if(!safe(old,d,q))return false;
    if constexpr(M!=21)old.half=b.half;
    if(M!=20&&old.ep!=b.ep&&core::rules::effective_ep(old)==core::rules::effective_ep(b))old.ep=b.ep;
    return old==b;
   }
   return recover(f[i].b,w+i,p-i)==b;
  }
 }
 void put(E& x,const Frame* f,const H* t,int p,int d,int q,U h){
  auto& b=f[p].b;
  if constexpr(M==1)write<1>(x,b,t,p,d,q,h);
  else if constexpr(M==6)x=planes(b,t,p,d,q);
  else if constexpr(M==12||M==18)x=deepPlane(b,t,p,d,q,M==18);
  else if constexpr(M==11||M==19)packed(x.w,t,p,d,h);
  else{
   if constexpr(M==7||M==8){
    U k;if constexpr(M==8)k=kept[p];else k=retained(f[0].b,b);
    if(delta(x,f[0].b,b,k,p,d,q)){NOTE(meters.packed++;)return;}
    NOTE(if(safe(b,d,q))meters.overflow++;else meters.history++;)
   }
   std::copy_n(t,p,x.w);
   x.w[5]=p==6?t[5]|32768:tag(b,p,d,h);
  }
 }
};
}
