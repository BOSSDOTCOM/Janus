#define NOMINMAX
#include <windows.h>
#include <immintrin.h>
#include <array>
#include <bit>
#include <chrono>
#include <cstdio>
#include <cassert>
#include <random>
#include <numeric>
#include <vector>
#include <algorithm>
using namespace std;
using U=unsigned;
constexpr U N=262144;
alignas(64) U in[N],table[1<<23],order[N];
inline U mix(U v){return rotl(v*0x9e3779b9u,11)^0x11abc731u;}
template<int M> __declspec(noinline) U micro(){
    U z=0;
    if constexpr(M==12){
        __m256i s=_mm256_setzero_si256();
        for(U i=0;i<N;i+=8){
            auto a=_mm256_mullo_epi32(_mm256_load_si256((const __m256i*)(in+i)),_mm256_set1_epi32(0x9e3779b9u));
            auto b=_mm256_xor_si256(_mm256_or_si256(_mm256_slli_epi32(a,11),_mm256_srli_epi32(a,21)),_mm256_set1_epi32(0x11abc731));
            s=_mm256_add_epi32(s,b);
        }
        alignas(32) U b[8]; _mm256_store_si256((__m256i*)b,s);
        for(U x:b)z+=x;
    }else if constexpr(M==13){
        #pragma clang loop vectorize(disable) interleave(disable) unroll(disable)
        for(U i=0;i<N;i++)z+=mix(in[i]);
    }else if constexpr(M==14||M==15){
        // Rolling sum of 16 cells with replacements. Same requested total after each edit.
        U a[16]={},total=0;
        for(U i=0;i<N;i++){
            U j=in[i]%16;
            if(M==14){
                total-=a[j];total+=in[i];a[j]=in[i];
            }else{
                a[j]=in[i];total=0;
                for(U x:a)total+=x;
            }
            z+=total;
        }
    }else if constexpr(M==16||M==17||M==18){
        #pragma clang loop vectorize(disable) interleave(disable) unroll(disable)
        for(U i=0;i<N;i++){
            U x=in[i];bool take=M==17?(x<0x08000000u):x<0x80000000u;
            if constexpr(M==18)z+=mix(x)&-U(take);
            else if(take){asm volatile("" : "+r"(x));z+=mix(x);}
        }
    }else{
        for(U i=0;i<N;i++){
            U x=in[i];
            if(M==0)z+=mix(x);
            if(M==1)z=mix(z^x);
            if(M==2)z+=popcount(x);
            if(M==3)z+=countr_zero(x);
            if(M==4)z+=table[i];
            if(M==5)z+=table[x&255];
            if(M==6)z+=table[x&((1<<23)-1)];
            if(M==7)z=table[z&255];
            if(M==8)z=table[z&((1<<23)-1)];
            if(M==9)z+=mix(mix(mix(mix(x))));
            if(M==10)z+=_pext_u32(x,0x33333333);
            if(M==11)z+=table[order[i]];
            if(M==19)z+=mix(x)*U(x<0x80000000u);
        }
    }
    return z;
}
template<size_t...I>auto funcs(index_sequence<I...>){return array<U(*)(),sizeof...(I)>{::micro<I>...};}
int main(){
    DWORD_PTR a,b;assert(GetProcessAffinityMask(GetCurrentProcess(),&a,&b));assert(SetThreadAffinityMask(GetCurrentThread(),a&-a));
    mt19937 r(19275);for(auto&x:in)x=r();
    // A random single cycle over 2^23 entries. Low eight bits induce a different, hot chain.
    vector<U> tmp(size(table));iota(tmp.begin(),tmp.end(),0);shuffle(tmp.begin(),tmp.end(),r);
    for(U i=0;i<tmp.size();i++)table[tmp[i]]=tmp[(i+1)%tmp.size()];
    iota(begin(order),end(order),0);shuffle(begin(order),end(order),r);
    auto f=funcs(make_index_sequence<20>());
    const char* names[]={"auto","chain","pop","scan","seq","small","large","chase1K","chase32M","heavy","pext","perm1M","avx2","scalar","inc16","full16","branch50","branch3","mask50","auto50"};
    U expect[20];
    for(int i=0;i<20;i++)expect[i]=f[i]();
    assert(expect[0]==expect[12]&&expect[0]==expect[13]&&expect[4]==expect[11]&&expect[14]==expect[15]&&expect[16]==expect[18]&&expect[16]==expect[19]);
    puts("block,order,name,n,ns,checksum");
    int ids[20];iota(begin(ids),end(ids),0);
    for(int t=0;t<12;t++){
        shuffle(begin(ids),end(ids),r);
        int p=0;
        for(auto i:ids){
            auto start=chrono::steady_clock::now();
            U z=f[i]();
            auto d=chrono::steady_clock::now()-start;
            assert(z==expect[i]);
            printf("%d,%d,%s,%u,%lld,%u\n",t,p++,names[i],N,(long long)chrono::duration_cast<chrono::nanoseconds>(d).count(),z);
        }
    }
}

