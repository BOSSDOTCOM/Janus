// Standalone startup diagnostic. No search. Preserve fresh vector lifetime.
#include "codec.h"
#include <windows.h>
#include <iostream>
#include <chrono>
#include <algorithm>
#include <random>
using namespace std;
using Clock=chrono::steady_clock;
volatile unsigned sink;
template<class T>__attribute__((noinline)) void escape(T* p,int n){
    asm volatile (""::"r"(p):"memory");
    sink=unsigned(p[n-1].lower);
}
template<class T>void one(int trial,int kb){
    int n=kb*1024/sizeof(T);
    auto a=Clock::now();
    vector<T> v(n);
    escape(v.data(),n);
    auto b=Clock::now();
    fill(v.begin(),v.end(),T{});
    escape(v.data(),n);
    auto c=Clock::now();
    vector<T>().swap(v);
    auto e=Clock::now();
    auto ns=[](auto end,auto start){return chrono::duration_cast<chrono::nanoseconds>(end-start).count();};
    cout<<trial<<','<<kb<<','<<sizeof(T)<<','<<n<<','<<ns(b,a)<<','<<ns(c,b)<<','<<ns(e,c)<<'\n';
}
int main(){
    if(!SetThreadAffinityMask(GetCurrentThread(),16))return 1;
    cout<<"round,KiB,record,slots,initNs,resetNs,freeNs\n";
    mt19937 gen(12010);
    vector<int> kb{4,16,32,64,128,184,256,512,1024,4096,16384,32768,65536};
    for(int i=0;i<11;i++){
        shuffle(kb.begin(),kb.end(),gen);
        for(int z:kb)one<mem::Mini>(i,z);
        one<mem::Big>(i,184);
    }
}
