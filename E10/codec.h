#pragma once
#include "../engine/proof.h"
#include <cstring>
#include <array>
#include <type_traits>
namespace mem{
using namespace janus;
using H=unsigned short;
#include "packed.h"
struct Mini {H w[6];short lower,upper;};
struct Wide {H w[6],tag;unsigned char ply,depth;short lower,upper;unsigned weight;};
struct Plane {U bits[4];unsigned meta;short lower,upper;};
using Big=proof::detail::Slot;
static_assert(sizeof(Mini)==16&&sizeof(Wide)==24&&sizeof(Plane)==40&&sizeof(Big)==184);
inline Board recover(Board x,const H* steps,int p){
    using namespace core::geometry;
    for(int i=0;i<p;i++){
        unsigned k=steps[i];int s=k>>9,t=(k>>3)&63;
        auto own=x.bb[x.side],foe=x.bb[!x.side];
        unsigned char who=(own[5]&sq(s))?5:target_type(own,sq(s));
        bool ep=!who&&t==x.ep;
        unsigned char victim=ep?0:(x.colors[!x.side]&sq(t))?target_type(foe,sq(t)):6;
        unsigned char special=ep?1:(who==5&&std::abs(t-s)==2?2:0);
        x=core::play(x,Move{s,t,int(k&7),victim!=6,who,victim,special});
    }
    return x;
}
inline bool safe(const Board& x,int d,int q){return x.half<8-d-q;}
inline Plane planes(const Board& b,const H* trail,int p,int d,int q){
    Plane x{};
    x.meta=p|(d<<3);
    if(!safe(b,d,q)){
        std::memcpy(x.bits,trail,2*p);
        x.meta|=64;
    }else{
        x.meta|=(b.rights<<7)|((b.ep+1)<<11)|(b.half<<18);
        auto a=b.bb[0],c=b.bb[1];
        x.bits[0]=b.colors[1];
        x.bits[1]=a[0]|a[2]|a[4]|c[0]|c[2]|c[4];
        x.bits[2]=a[1]|a[2]|a[5]|c[1]|c[2]|c[5];
        x.bits[3]=a[3]|a[4]|a[5]|c[3]|c[4]|c[5];
    }
    return x;
}
template<int M>using Record=std::conditional_t<(M==1||M==2),Big,
    std::conditional_t<M==4,Plane,std::conditional_t<M==5||(M>=14&&M<=21),Wide,Mini>>>;
template<int M>inline void write(Record<M>& x,const Board& b,const H* trail,int p,int d,int q,U h){
    if constexpr(M==1||M==2){
        x.board=b;x.ply=p;x.depth=d;x.q=q;std::copy_n(trail,p,x.trail);
    }else if constexpr(M==4)x=planes(b,trail,p,d,q);
    else if constexpr(std::is_same_v<Record<M>,Wide>){
        std::copy_n(trail,p,x.w);
        x.tag=h>>48;x.ply=p;x.depth=d;
    }else if constexpr(M==22){
        for(int i=0;i<6;i++)x.w[i]=(i<p?trail[i]:0)|((((p|(d<<3))>>i)&1)<<15);
    }else if constexpr(M==24){
        // Handwritten alternative. In the range p<=5 an unused lane
        // carries both context and a nine-bit tag. At p=6 necessarily d=1.
        std::copy_n(trail,p,x.w);
        x.w[5]=p==6?trail[5]|32768:((h>>55)<<6)|(d<<3)|p;
    }else packed(x.w,trail,p,d,h);
}
template<int M>inline int compatible(const Record<M>& x,const Board& root,const Board& b,const H* trail,int p,int d,int q,U h){
    if constexpr(M==1||M==2){
        if(x.ply!=p||x.depth!=d||x.q!=q||x.board!=b)return 0;
        if(std::equal(trail,trail+p,x.trail))return 1;
        return safe(b,d,q)?2:0;
    }else if constexpr(M==4){
        if((x.meta&63)!=unsigned(p|(d<<3)))return 0;
        Plane r=planes(b,trail,p,d,q);
        return x.meta==r.meta&&!std::memcmp(r.bits,x.bits,32);
    }else{
        H tmp[6];
        if constexpr(std::is_same_v<Record<M>,Wide>){
            if(x.ply!=p||x.depth!=d||x.tag!=(h>>48))return 0;
            std::copy_n(x.w,p,tmp);
        }else if constexpr(M==24){
            if(p==6){
                if(d!=1||x.w[5]<32768)return 0;
                tmp[5]=x.w[5]&32767;
            }else if(x.w[5]!=(((h>>55)<<6)|(d<<3)|p))return 0;
            std::copy_n(x.w,std::min(p,5),tmp);
        }else if constexpr(M==22){
            for(int i=0;i<6;i++){
                if((x.w[i]>>15)!=(((p|(d<<3))>>i)&1))return 0;
                tmp[i]=x.w[i]&32767;
            }
        }else{
            if(!plausible(x.w,p,d,h))return 0;
            for(int i=0;i<p;i++)tmp[i]=decode(x.w[i]);
        }
        int j=0;while(j<p&&tmp[j]==trail[j])j++;
        if(j==p)return 1;
        if constexpr(M==3||M==8)return 0;
        bool ok=safe(b,d,q);
        if constexpr(M==9)ok|=j>=p+d+q-4||(p+d+q<=8&&root.rights!=b.rights);
        if(!ok)return 0;
        return recover(root,tmp,p)==b?2:0;
    }
}
inline int down(int v){return v>=0?v/16*16:-((-v+15)/16*16);}
inline int up(int v){return -down(-v);}
template<int M>inline int remaining(const Record<M>& x){
    if constexpr(M==1||M==2||std::is_same_v<Record<M>,Wide>)return x.depth;
    else if constexpr(M==4)return (x.meta>>3)&7;
    else if constexpr(M==24)return x.w[5]>=32768?1:(x.w[5]>>3)&7;
    else if constexpr(M==22)return (x.w[3]>>15)|((x.w[4]>>15)<<1)|((x.w[5]>>15)<<2);
    else return x.w[1]>>13;
}
}
