#pragma once
#include "core.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cassert>
#include <cstdio>
#include <cstring>
using core::U;
using core::Board;
using core::Move;
using std::popcount;
inline int take(U& x){int j=std::countr_zero(x);x&=x-1;return j;}
inline U tick(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
struct Tot{
    int a,m,t;
    void add(Tot z){a+=z.a;m+=z.m;t+=z.t;}
    bool operator==(const Tot&)const=default;
};
#include "plans.h"
enum Method {Full,Byte,Expert,Static,Ctx,HandCap,AutoCap,Simple,Split,Random,Axis,Node,Blank,
             Separate,HandFuse,AutoFuse,Eager,Shared,Lazy,Num};
constexpr const char* names[]={"full","byte","expert","static","context","handcap","autocap","simple","factor","random","axis","node","blank",
 "separate","manual","fused","eager","shared","lazy"};
inline U pieces(const Board& b,int f,int c){return b.bb[c][f?2:3]|b.bb[c][4];}
inline U sources(const Board& b,int f){return pieces(b,f,0)|pieces(b,f,1);}
inline unsigned char counts[107648];
inline U dependency[2][64],contextual[107648];
struct Factor{U mask;unsigned base;};
struct Plan{Factor part[4];int count,zero;};
inline Plan layouts[3][128];
inline int8_t delta[3][32768];
inline int factor(int mode,int f,int s,U o){
    const Plan&p=layouts[mode][64*f+s];
    int v=p.zero;
    for(int j=0;j<p.count;j++){
        auto m=p.part[j];v+=delta[mode][m.base+_pext_u64(o,m.mask)];
    }
    return v;
}
inline U ray(int f,int s,U o){
    U a=0;
    for(int d:{-9,-8,-7,-1,1,7,8,9}){
        if((abs(d)==1||abs(d)==8)!=(!f))continue;
        int i=s;
        while(true){
            int j=i+d;
            if(unsigned(j)>=64||abs(j%8-i%8)>1)break;
            U b=1ull<<j;a|=b;
            if(b&o)break;
            i=j;
        }
    }
    return a;
}
void prepare(){
    U last=tick();
    auto report=[&](const char*stage){U end=tick();fprintf(stderr,"%s %llu ns\n",stage,end-last);last=tick();};
    core::init();report("core");
    for(int i=0;i<107648;i++)counts[i]=popcount(core::geometry::attacks[i]);
    report("byte");
    for(int f=0;f<2;f++)for(int d=0;d<64;d++)for(int s=0;s<64;s++)
        if(ray(f,s,1ull<<d)!=ray(f,s,0))dependency[f][d]|=1ull<<s;
    report("static");
    for(int f=0;f<2;f++)for(int d=0;d<64;d++){
        U mask=core::relevant(f,d);
        for(unsigned i=0;i<(1u<<popcount(mask));i++){
            U o=_pdep_u64(i,mask),src=dependency[f][d],result=0;
            while(src){
                int s=take(src);
                if(ray(f,s,o)!=ray(f,s,o|(1ull<<d)))result|=1ull<<s;
            }
            contextual[core::index(f,d,o)]=result;
        }
    }
    report("context");
    for(int m=0;m<3;m++){
        int next=0;
        for(int r=0;r<128;r++){
            int f=r/64,s=r%64;
            U mask=core::relevant(f,s),line=0,used=0;
            for(int i=0;i<64;i++)if(f?i/8-i%8==s/8-s%8:i/8==s/8)line|=1ull<<i;
            Plan&p=layouts[m][r];
            p.zero=popcount(core::slide(f,s,0));
            for(int j=0;j<4;j++){
                U a=m==0?autoplan[r][j]:m==1?randomplan[r][j]:j==0?line&mask:j==1?~line&mask:0;
                if(!a)continue;
                assert((used&a)==0);used|=a;
                p.part[p.count++]={a,unsigned(next)};
                for(int k=0;k<(1<<popcount(a));k++){
                    assert(next<32768);
                    delta[m][next++]=popcount(core::slide(f,s,_pdep_u64(k,a)))-p.zero;
                }
            }
            assert(used==mask);
        }
        fprintf(stderr,"layout %d active bytes %d metadata %zu\n",m,next,sizeof(layouts[m]));
        report("layout");
    }
    for(int f=0;f<2;f++)for(int s=0;s<64;s++){
        U mask=core::relevant(f,s),inverse=0;
        for(int j=0;j<64;j++)if(core::relevant(f,j)&(1ull<<s))inverse|=1ull<<j;
        assert(inverse==dependency[f][s]);
        for(int k=0;k<(1<<popcount(mask));k++){
            U o=_pdep_u64(k,mask),a=ray(f,s,o);
            assert(core::slide(f,s,o)==a&&core::slide(f,s,o|~mask)==a);
            assert(counts[core::index(f,s,o)]==popcount(a));
            assert(contextual[core::index(f,s,o)]==(a&inverse));
            for(int m=0;m<3;m++)assert(factor(m,f,s,o)==popcount(a));
        }
    }
    report("verify_tables");
}
template<int M> inline int single(int f,int s,U o){
    if constexpr(M==Byte||M==Simple)return counts[core::index(f,s,o)];
    if constexpr(M>=Split&&M<=Axis)return factor(M-Split,f,s,o);
    return popcount(core::slide(f,s,o));
}
struct Memo{int8_t v[2][64];int sum;};
template<int M,bool Signed,bool Save=false> inline int rebuild(const Board&b,Memo&out){
    int a=0;U o=occ(b);
    for(int f=0;f<2;f++){
        U src=sources(b,f);
        while(src){
            int s=take(src);
            int v=single<M>(f,s,o);
            if(Signed&&((b.colors[1]>>s)&1))v=-v;
            a+=v;
            if(Save)out.v[f][s]=int8_t(v);
        }
    }
    if(Save)out.sum=a;
    return a;
}
template<int M> constexpr bool cached=(M>=Expert&&M<=Simple)||M==Node;
template<int M,bool Signed> inline int initCount(const Board&b,Memo&out){
    return rebuild<M,Signed,cached<M>>(b,out);
}
template<int M,bool Signed> inline int update(const Board&p,const Board&b,Move m,const Memo&prev,Memo&out,bool keep,bool many){
    if constexpr(!cached<M>)return rebuild<M,Signed>(b,out);
    bool split=(M==HandCap||M==AutoCap||M==Simple);
    if((split&&!m.capture)||(M==Node&&!many)){
        if(keep)return rebuild<M,Signed,true>(b,out);
        return rebuild<M,Signed>(b,out);
    }
    if(keep)std::memcpy(&out,&prev,sizeof(out));
    U o=occ(p),z=occ(b),change=o^z;
    U dirty[2]={0,0};
    while(change){
        int s=take(change);
        for(int f=0;f<2;f++){
            if(M==Expert||M==HandCap||M==Simple)dirty[f]|=core::slide(f,s,o);
            else if(M==Ctx)dirty[f]|=contextual[core::index(f,s,o)];
            else dirty[f]|=dependency[f][s];
        }
    }
    int a=prev.sum;
    for(int f=0;f<2;f++){
        U old=sources(p,f),now=sources(b,f);
        U diff=dirty[f]|(old^now);
        if(Signed)diff|=p.colors[0]^b.colors[0];
        U rem=old&diff,add=now&diff;
        while(rem)a-=prev.v[f][take(rem)];
        while(add){
            int s=take(add),v=single<M>(f,s,z);
            if(Signed&&((b.colors[1]>>s)&1))v=-v;
            a+=v;
            if(keep)out.v[f][s]=int8_t(v);
        }
    }
    if(keep)out.sum=a;
    return a;
}
// Fused consumers share geometry. Never cache a label-dependent reduction across color edits.
struct Rays{U a[2][64];};
template<int R> __declspec(noinline) int separate(const Board&b){
    int z=0;
    for(int c=0;c<2;c++)for(int f=0;f<2;f++){
        U src=pieces(b,f,c);
        while(src){
            U a=core::slide(f,take(src),occ(b));
            z+=popcount(R==0?a:R==1?a&~b.colors[c]:a&b.colors[1-c]);
        }
    }
    return z;
}
template<int M,int R> inline Tot fuse(const Board&b,const Board*parent,const Rays*prev,Rays*out){
    if constexpr(M==Separate)return {separate<0>(b),R&1?separate<1>(b):0,R&2?separate<2>(b):0};
    U dirty[2]={0,0};
    if constexpr(M==Shared||M==Lazy){if(parent&&(M==Shared||popcount(occ(b)^occ(*parent))==1)){
        U delta=occ(b)^occ(*parent);
        while(delta){
            int i=take(delta);
            dirty[0]|=dependency[0][i];dirty[1]|=dependency[1][i];
        }
        for(int f=0;f<2;f++)dirty[f]|=sources(*parent,f)^sources(b,f);
    }else dirty[0]=dirty[1]=~0ull;}
    Tot res{};
    for(int c=0;c<2;c++)for(int f=0;f<2;f++){
        U src=pieces(b,f,c);
        while(src){
            int s=take(src);
            if constexpr(M==AutoFuse){
                res.add(combined<R>(f,s,occ(b),b.colors[c],b.colors[1-c]));
                continue;
            }
            U a;
            if constexpr(M==Shared||M==Lazy){
                a=(dirty[f]>>s&1)?core::slide(f,s,occ(b)):prev->a[f][s];
                if(out)out->a[f][s]=a;
            }else a=core::slide(f,s,occ(b));
            if constexpr(M==HandFuse)res.add({popcount(a),R&1?popcount(a&~b.colors[c]):0,R&2?popcount(a&b.colors[1-c]):0});
            else if constexpr(M==Eager){
                Tot z=emit<3>(a,b.colors[c],b.colors[1-c]);
                asm volatile("" : "+r"(z.a),"+r"(z.m),"+r"(z.t));
                res.add(z);
            }else res.add(emit<R>(a,b.colors[c],b.colors[1-c]));
        }
    }
    if(!(R&1))res.m=0;
    if(!(R&2))res.t=0;
    return res;
}
