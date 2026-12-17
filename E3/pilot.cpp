#define NOMINMAX
#include <windows.h>
#include <array>
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
using namespace std;
struct Edge { uint16_t x,z; uint8_t e,old; };
unsigned char y[512],hold[512][18],answer[256][18];
unsigned calc(unsigned x){
    unsigned a=x&3,b=x>>2&3,c=x>>4&3,w=2+(x>>6&1);
    return ((a?a:c)==w)+((b?b:c)==w);
}
unsigned apply(unsigned x,unsigned e){
    if(e<12){ unsigned s=2*(e/4); return (x&~(3u<<s))|((e%4)<<s); }
    if(e==12)return (x&3)&&(x&48)?(x&~51u)|((x&3)<<4):x;
    if(e==13)return x^64;
    if(e==14)return (x&~64u)|((x>>1)&64);
    if(e<17)return (x&~128u)|((e-15)<<7);
    return x^256;
}
#define K(name,expr) extern "C" __declspec(noinline) unsigned name(const Edge *p,unsigned n){unsigned sum=0;for(unsigned i=0;i<n;i++){auto t=p[i];sum+=(expr);}return sum;}
K(arithmetic,calc(t.z))
K(packed,y[t.z])
K(manual,t.e>=15?t.old:calc(t.z))
K(exact,hold[t.x][t.e]?t.old:calc(t.z))
K(predict,answer[t.x&255][t.e])
int main(){
    if(fread(y,1,sizeof y,stdin)!=sizeof y||fread(hold,1,sizeof hold,stdin)!=sizeof hold||fread(answer,1,sizeof answer,stdin)!=sizeof answer)return 1;
    DWORD_PTR avail=0,systemmask=0;
    GetProcessAffinityMask(GetCurrentProcess(),&avail,&systemmask);
    auto mask=avail&-avail;
    auto pinned=mask && SetThreadAffinityMask(GetCurrentThread(),mask)!=0;
    fprintf(stderr,"mask=%llu pinned=%d sizeofEdge=%zu\n",(unsigned long long)mask,pinned,sizeof(Edge));
    auto edge=[](unsigned x,unsigned e){return Edge{uint16_t(x),uint16_t(apply(x,e)),uint8_t(e),y[x]};};
    const char *names[]={"arithmetic","packed","manual","exact","predict"};
    unsigned (*fn[])(const Edge*,unsigned)={arithmetic,packed,manual,exact,predict};
    for(unsigned x=0;x<512;x++) for(unsigned e=0;e<18;e++){
        auto t=edge(x,e);
        for(auto f:fn)if(f(&t,1)!=y[t.z])return 2;
    }
    fprintf(stderr,"9216 x 5 checked\n");
    mt19937 rng(20261214);
    puts("mix,trial,position,kernel,ns,sum,manual_holds,exact_holds");
    for(auto mix:{"uniform","contact","quiet"}){
        vector<Edge> a;
        unsigned hits=0,mhits=0,expected=0;
        for(unsigned i=0;i<262144;i++){
            unsigned x=rng()%512,e=rng()%(mix[0]=='u'?18:39);
            if(e>=18)e=(mix[0]=='c'?12:15)+e%3;
            auto t=edge(x,e); a.push_back(t);expected+=y[t.z];hits+=hold[x][e];mhits+=e>=15;
        }
        array<int,5> order={0,1,2,3,4};
        for(int r=0;r<=9;r++){
            shuffle(a.begin(),a.end(),rng); shuffle(order.begin(),order.end(),rng);
            int pos=0;
            for(int j:order){
                auto start=chrono::steady_clock::now();
                unsigned s=fn[j](a.data(),unsigned(a.size()));
                auto delta=chrono::steady_clock::now()-start;
                if(s!=expected)return 3;
                if(r)printf("%s,%d,%d,%s,%lld,%u,%u,%u\n",mix,r,++pos,names[j],(long long)chrono::duration_cast<chrono::nanoseconds>(delta).count(),s,mhits,hits);
            }
        }
    }
}
