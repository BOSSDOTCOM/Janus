#pragma once
#include "../engine/search.h"
#include <array>
namespace conventional {
using core::Board;
using core::U;
using namespace core::geometry;
using Facts=std::array<int,17>;
constexpr U fileA=0x0101010101010101ULL;
inline Facts one(const Board& b,int c){
    auto t=b.bb[c];auto pawns=t[0];
    U occ=core::occ(b);
    int k=std::countr_zero(t[5]),r=(k/8)^(7*c),f=k%8;
    Facts a{};
    a[6]=std::popcount(t[2])>=2;
    a[13]=(f==3||f==4)+(r!=0);
    a[14]=3;
    if(r<7)a[14]-=std::popcount(pawns&(U(7)<<(8*(k/8+1-2*c)+std::clamp(f,1,6)-1)));
    a[15]=std::popcount(core::slide(0,k,occ)|core::slide(1,k,occ));
    U seen=0;
    U zone=king[std::countr_zero(b.bb[1-c][5])];
    for(int j=0;j<=4;j++){
        a[0]+=std::array{100,320,330,500,900}[j]*std::popcount(t[j]);
        for(U u=t[j];u;){
            int s=take(u),x=s%8,y=s/8^(7*c);
            if(j==0){
                a[2]+=y;
                a[7]+=x>=3&&x<=4&&y>=2&&y<=4;
                U here=fileA<<x,near=(x?here>>1:0)|(x<7?here<<1:0);
                a[8]+=bool(here&seen);seen|=here;
                a[9]+=!(near&pawns);
                U ahead=c?(U(1)<<(8*(s/8)))-1:~U(0)<<(8*(1+s/8));
                a[10]+=(y-1)*(y-1)*!(ahead&(near|here)&b.bb[1-c][0]);
                if(x==0||x==7)a[12]+=y-1;
            }else{
                U at;
                if(j==1){at=knight[s];a[5]+=std::popcount(at&~b.colors[c]);}
                else{
                    at=j==2?core::slide(1,s,occ):j==3?core::slide(0,s,occ):(core::slide(0,s,occ)|core::slide(1,s,occ));
                    a[1]+=std::popcount(at);
                }
                if(j<=2){a[3]+=std::min(x,7-x)+std::min(y,7-y);a[4]+=y>0;}
                if(j==3)a[11]+=!(pawns&(fileA<<x));
                a[16]-=bool(zone&at); // opponents' access, after side difference
            }
        }
    }
    return a;
}
inline Facts features(const Board& b){
    auto own=one(b,b.side),opp=one(b,1-b.side);
    for(int i=0;i<17;i++)own[i]-=opp[i];
    return own;
}
}
