#pragma once
#include <immintrin.h>
#include <cstdint>
#include "derived.h"
using U=uint32_t;
using W=uint64_t;
struct State { W n; U t,y; };
struct Action { unsigned char j,e,q; };
struct Command { U j,e; };
enum {Arithmetic,Vector,Word,Dense,Compact,Increment,Hybrid,Exact,Conservative,Masked,Predict,Group2,Group3,Shuffle,Polynomial,Methods};
constexpr const char* names[]={"arithmetic","vector","word","dense","compact","increment","hybrid","exact","conservative","masked","predict","group2","group3","shuffle","polynomial"};
template<int K> constexpr U keep=U((W(1)<<(2*K))-1);
inline U raw(State x,U j){return ((x.n>>(4*j))&15)|(x.t<<4);}
inline U hit(U p){U a=p&3,b=p>>2&3,c=p>>4&3,w=2+(p>>6&1);return ((a?a:c)==w)+((b?b:c)==w);}
inline bool apply(State &x,Command a){
    U e=a.e,m=a.j*4;
    if(e<8){
        m+=(e&4)>>1;
        x.n=(x.n&~(3ull<<m))|(W(e&3)<<m);
    }else if(e<12)x.t=(x.t&~3u)|(e&3);
    else if(e==12){
        U v=x.n>>m&3;
        if(!v||!(x.t&3))return false;
        x.n&=~(3ull<<m);x.t=(x.t&~3u)|v;
    }else if(e==13)x.t^=4;
    else if(e==14)x.t=(x.t&~4u)|((x.t>>1)&4);
    else if(e<17)x.t=(x.t&~8u)|((e-15)<<3);
    else x.t^=16;
    return true;
}
inline __m128i nibbles(W n){
    auto a=_mm_cvtsi64_si128(n);
    return _mm_and_si128(_mm_unpacklo_epi8(a,_mm_srli_epi16(a,4)),_mm_set1_epi8(15));
}
inline U pack(__m128i v){
    auto p=_mm_maddubs_epi16(v,_mm_set1_epi16(0x0401));
    auto b=_mm_packus_epi16(p,p);
    return _pext_u64(_mm_cvtsi128_si64(b),0x0f0f0f0f0f0f0f0full);
}
template<int M,int K> inline U compute(State x){
    U y=0;
    if constexpr(M==Vector){
        auto s=nibbles(x.n);
        auto f=[&](auto h){
            auto a=_mm_and_si128(h,_mm_set1_epi8(3));
            auto z=_mm_blendv_epi8(a,_mm_set1_epi8(x.t&3),_mm_cmpeq_epi8(a,_mm_setzero_si128()));
            return _mm_cmpeq_epi8(z,_mm_set1_epi8(2+((x.t>>2)&1)));
        };
        y=pack(_mm_sub_epi8(_mm_setzero_si128(),_mm_add_epi8(f(s),f(_mm_srli_epi16(s,2)))));
    }else if constexpr(M==Word){
        constexpr W b=0x5555555555555555ull,h=0x1111111111111111ull;
        U w=2+(x.t>>2&1);
        auto eq=[&](W a){return b&~(a|(a>>1));};
        W v=eq(x.n^(w*b))|(eq(x.n)&-W((x.t&3)==w));
        y=_pext_u64((v&h)+((v>>2)&h),3*h);
    }else if constexpr(M==Shuffle){
        y=pack(_mm_shuffle_epi8(_mm_load_si128((const __m128i*)lut[rowid[x.t]]),nibbles(x.n)));
    }else if constexpr(M==Polynomial){
        y=_pext_u64(derived(x.n,x.t),0x3333333333333333ull);
    }else if constexpr(M==Group2||M==Group3){
        constexpr int G=M==Group2?2:3;
        auto r=rowid[x.t];
        for(int i=0;i<K;i+=G){
            U z=x.n>>(4*i);
            y|=U(G==2?group2[r][z&255]:group3[r][z&4095])<<(2*i);
        }
    }else if constexpr(M==Arithmetic){
        #pragma clang loop vectorize(disable) interleave(disable) unroll(disable)
        for(int i=0;i<K;i++)y|=hit(raw(x,i))<<(2*i);
    }else{
        for(int i=0;i<K;i++){
            U s=raw(x,i);
            y|=U(M==Dense?full[s]:small[s&127])<<(2*i);
        }
    }
    return y&keep<K>;
}
template<int K> inline U quick(State x){
    if constexpr(K==1)return compute<Compact,K>(x);
    return compute<Word,K>(x);
}
template<int M,int K> inline void init(State&x){
    if constexpr(M>=Increment&&M<=Predict)x.y=quick<K>(x);
}
template<int M,int K> inline void repair(State&z,State x,Command c,bool ok,bool demand){
    if constexpr(M<Increment||M>Predict){
        if(demand)z.y=compute<M,K>(z);
    }else if constexpr(M==Hybrid){
        // Defer invalidated values with a flag in t? No spare flag needed:
        // hybrid caller tracks validity and rebuilds after undemanded edits.
        if(!demand)return;
        if(!ok||c.e>=15)return;
        if(c.e>=8){z.y=quick<K>(z);return;}
        U s=2*c.j;
        z.y=(x.y&~(3u<<s))|(U(small[raw(z,c.j)&127])<<s);
    }else if constexpr(M==Increment||M==Conservative){
        if(!ok||(M==Conservative?bool(static_hold[c.e]):c.e>=15))return;
        if(c.e>=8){
            if(M==Conservative||x.n!=z.n||((x.t^z.t)&7))z.y=quick<K>(z);
        }else{
            U s=2*c.j;
            z.y=(x.y&~(3u<<s))|(U(small[raw(z,c.j)&127])<<s);
        }
    }else if constexpr(M==Masked){
        U val=quick<K>(z),mask=0u-U(ok&&c.e<15);
        z.y=x.y^((x.y^val)&mask);
    }else{
        if(!ok)return;
        for(U i=0;i<K;i++){
            if(i!=c.j&&c.e<8)continue;
            U e=c.e==12&&i!=c.j?8+(z.t&3):c.e;
            U v=raw(x,i);
            if constexpr(M==Exact)if(skip[v][e])continue;
            U h=M==Predict?forward[v&255][e]:small[raw(z,i)&127];
            z.y=(z.y&~(3u<<(2*i)))|(h<<(2*i));
        }
    }
}
