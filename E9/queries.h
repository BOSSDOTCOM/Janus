#pragma once
#include "derived.h"
inline bool retain(int p){return p==7||p==12||(p>=18&&p<=67);}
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
    if(p==68||p==72)return d>=3;
    if(p==69||p==70||p==71||p==73)return 1;
    if(p>=20&&p<68)return derived(p>=44?p-24:p,d,ply,i,a,b);
    return 1;
}
