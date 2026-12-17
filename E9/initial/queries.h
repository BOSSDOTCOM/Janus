#pragma once
#include "derived.h"
inline bool retain(int p){return p==7||p==12||p>=20;}
inline int query(int p,int d,int ply,int i,int a,int b){
    if(p==0||p==9)return 0;
    if(p>=2&&p<=4)return d>=p;
    if(p==5)return 16;
    if(p==6)return 64;
    if(p==10)return d>=2;
    if(p==14)return ply==0;
    if(p==15)return ply>0;
    if(p==16)return d>=2&&i>=2;
    if(p==17)return d>=3;
    if(p>=20)return derived(p,d,ply,i,a,b);
    return 1;
}
