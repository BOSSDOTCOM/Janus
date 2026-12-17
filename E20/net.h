#pragma once
// JN20 v1. Deliberately independent of the trainer. Integer arithmetic on x64.
#include <fstream>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <algorithm>
#include <cstdint>
#include <array>
#include <string>
#include "../engine/search.h"
#if defined(__AVX2__) && !defined(CORE_PORTABLE)
#include <immintrin.h>
#endif
#ifdef _WIN32
extern "C" __declspec(dllimport) long __stdcall BCryptHash(void*,unsigned char*,unsigned long,unsigned char*,unsigned long,unsigned char*,unsigned long);
extern "C" __declspec(dllimport) long __stdcall BCryptOpenAlgorithmProvider(void**,const wchar_t*,const wchar_t*,unsigned long);
extern "C" __declspec(dllimport) long __stdcall BCryptCloseAlgorithmProvider(void*,unsigned long);
#else
#include <openssl/sha.h>
#endif
namespace neuro {
using core::Board;using core::Move;
inline std::string identity;
constexpr int value[]={100,320,330,500,900,0};
inline void require(bool v,const char* what){if(!v)throw std::runtime_error(what);}
inline std::string digest(unsigned char* p,unsigned n){
    unsigned char h[32];
#ifdef _WIN32
    void* alg=nullptr;
    require(BCryptOpenAlgorithmProvider(&alg,L"SHA256",nullptr,0)==0,"SHA256 provider");
    auto code=BCryptHash(alg,nullptr,0,p,n,h,32);
    BCryptCloseAlgorithmProvider(alg,0);
    require(code==0,"digest");
#else
    require(SHA256(p,n,h)!=nullptr,"digest");
#endif
    std::string s;
    for(auto x:h)for(int i:{4,0})s.push_back("0123456789abcdef"[(x>>i)&15]);
    return s;
}
template<int W,int B> struct Net {
    static_assert((W==32||W==64)&&(B==1||B==4));
    using Row=std::array<short,W>;
    alignas(64) Row x[B*768],bias,head[2];
    int intercept;
    void load(const std::string& path,const std::string& expected=""){
        std::ifstream f(path,std::ios::binary|std::ios::ate);
        // 12 int32, feature rows, hidden bias, two heads, 64 ASCII hash digits.
        constexpr int bytes=48+(768*B+3)*W*2;
        require(f&&f.tellg()==bytes+64,"file size");
        f.seekg(0);
        std::vector<unsigned char> z(bytes+64);
        require(bool(f.read((char*)z.data(),bytes+64)),"model read");
        auto id=digest(z.data(),bytes);
        require(id==std::string((char*)z.data()+bytes,64)&&(expected.empty()||expected==id),"model identity");
        int h[12];std::memcpy(h,z.data(),48);
        constexpr int format[]={0x30324e4a,1,W,B,768,1,1024,8,8192,26000,1};
        require(!std::memcmp(h,format,sizeof format),"model header");
        require(h[11]>=-8192&&h[11]<=8192,"intercept");intercept=h[11];
        auto q=z.data()+48;
        auto take=[&](Row& a,int cap){
            std::memcpy(a.data(),q,W*2);q+=W*2;
            for(int w:a)require(w>=-cap&&w<=cap,"parameter range");
        };
        for(auto& a:x)take(a,768);
        take(bias,1024);take(head[0],2040);take(head[1],2040);
        identity=id;
    }
    static inline int bucket(const Board& b,int p){
        if constexpr(B==1)return 0;
        int k=std::countr_zero(b.bb[p][5])^(p*56);
        return k>=16?3:(k%8<3?0:k%8<5?1:2);
    }
    static inline int index(int p,int piece,int color,int square){
        return (((color^p)*6+piece)<<6)+(square^(56*p));
    }
    struct alignas(64) State {Row a[2];int material;};
    inline void rebuild(const Board& b,int p,Row& a) const{
        a=bias;
        const Row* table=x+768*bucket(b,p);
        for(int c=0;c<2;c++)for(int j=0;j<6;j++)for(auto u=b.bb[c][j];u;u&=u-1){
            auto& r=table[index(p,j,c,std::countr_zero(u))];
            for(int k=0;k<W;k++)a[k]+=r[k];
        }
    }
    inline void refresh(const Board& b,State& s) const{
        s.material=0;
        for(int j=0;j<5;++j)s.material+=value[j]*(std::popcount(b.bb[0][j])-std::popcount(b.bb[1][j]));
        for(int p:{0,1})rebuild(b,p,s.a[p]);
    }
    inline void step(const Board& b,const Board& child,Move m,const State& s,State& t)const{
        int c=b.side;
        int landed=m.promo?m.promo:m.piece;
        int gain=value[landed]-value[m.piece]+(m.capture?value[m.victim]:0);
        t.material=s.material+(c?-gain:gain);
        for(int p:{0,1}){
            int g=bucket(child,p);
            if constexpr(B!=1)if(g!=bucket(b,p)){rebuild(child,p,t.a[p]);continue;}
            auto f=x+768*g;
            auto& out=t.a[p];auto& in=s.a[p];
            auto& leave=f[index(p,m.piece,c,m.from)];
            auto& arrive=f[index(p,landed,c,m.to)];
            if(m.capture){
                auto& gone=f[index(p,m.victim,1-c,m.to^(m.special==1?8:0))];
                for(int k=0;k<W;k++)out[k]=short(in[k]-leave[k]-gone[k]+arrive[k]);
            }else{
                for(int k=0;k<W;k++)out[k]=short(in[k]-leave[k]+arrive[k]);
                if(m.special==2){
                    auto& r0=f[index(p,3,c,56*c+(m.to>m.from?7:0))];
                    auto& r1=f[index(p,3,c,(m.from+m.to)/2)];
                    for(int k=0;k<W;k++)out[k]=short(out[k]-r0[k]+r1[k]);
                }
            }
        }
    }
    int score(const State& s,int stm)const{
        int v=0;
#if defined(__AVX2__) && !defined(CORE_PORTABLE) && !defined(AUTO_HEAD)
        __m256i sum=_mm256_setzero_si256();
        for(int a:{0,1})for(int i=0;i<W;i+=16){
            auto r=_mm256_loadu_si256((const __m256i*)&s.a[a^stm][i]);
            r=_mm256_max_epi16(r,_mm256_setzero_si256());
            r=_mm256_min_epi16(r,_mm256_set1_epi16(1024));
            r=_mm256_slli_epi16(r,4);
            auto t=_mm256_mulhrs_epi16(r,r);
            auto w=_mm256_loadu_si256((const __m256i*)&head[a][i]);
            sum=_mm256_add_epi32(sum,_mm256_madd_epi16(t,w));
        }
        int part[8];
        _mm256_storeu_si256((__m256i*)part,sum);
        for(int u:part)v+=u;
#else
        for(int a:{0,1}){
            auto& u=s.a[stm^a];
            for(int i=0;i<W;i++){
                int r=std::clamp<int>(u[i],0,1024);
                v+=((r*r+64)>>7)*head[a][i];
            }
        }
#endif
        long long z=v+8192LL*intercept;
        int residual=int((z+(z<0?-32768:32768))/65536);
        return std::clamp((stm?-s.material:s.material)+residual,-26000,26000);
    }
    // Different indexing loop and wide scalar products for the audit.
    int scalar(const Board& b,State& dst)const{
        long long sum=8192LL*intercept;int m=0;
        int a[2][W];
        for(int p:{0,1})for(int u=0;u<W;u++)a[p][u]=bias[u];
        for(int square=0;square<64;square++)for(int c:{0,1})if(b.colors[c]>>square&1){
            int type=0;while(!(b.bb[c][type]>>square&1))++type;
            m+=c?-value[type]:value[type];
            for(int p:{0,1}){
                int id=768*bucket(b,p)+(c==p?0:384)+type*64+(p?8*(7-square/8):8*(square/8))+square%8;
                for(int u=0;u<W;u++)a[p][u]+=x[id][u];
            }
        }
        dst.material=m;
        for(int p:{0,1})for(int u=0;u<W;u++){
            dst.a[p][u]=static_cast<short>(a[p][u]);
            long long y=std::min(1024,std::max(0,a[p][u]));
            sum+=(y*y+64)/128*head[p==b.side?0:1][u];
        }
        int residual=static_cast<int>((std::abs(sum)+32768)/65536);
        return std::clamp((b.side?-m:m)+(sum<0?-residual:residual),-26000,26000);
    }
};
}
