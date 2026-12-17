#pragma once
#include "codec.h"
namespace mem {
#ifdef FAST10
#define METER(...)
#else
#define METER(...) __VA_ARGS__
#endif
struct Counts{
 U reads=0,match=0,used=0,stores=0,joins=0,evict=0,reject=0,older=0,both=0,merged=0,cross=0,ev=0,moves=0,hints=0,hitMore=0,evalLost=0,untouched=0,once=0,many=0,touched=0,scan=0;
};
struct Life{int lo=0,hi=0;unsigned times=0;bool touched=false;U birth=0,price=0;};
struct Result{full::Answer answer;U visits;Counts c;};
template<int M>struct Bank{
    static constexpr int width=M>=14&&M<=21?4:1;
    using E=Record<M>;
    std::vector<E> data;
    unsigned sets;
    Counts c{};
#ifndef FAST10
    std::vector<Life> logs;
#endif
    explicit Bank(int n):data(M?n:0),sets(n/width){
        if(n<width||n%width)throw std::invalid_argument("budget");
        METER(logs.resize(data.size());)
    }
    int idx(U h)const{
        if((sets&(sets-1))==0)return unsigned(h)&(sets-1);
        return unsigned((U(unsigned(h))*sets)>>32);
    }
    void drain(int i){
        METER(auto& z=logs[i];if(z.birth){if(!z.times)c.untouched++;else if(z.times==1)c.once++;else c.many++;z.birth=0;})
    }
    void close(){METER(for(int i=0;i<int(data.size());i++)drain(i);)}
    bool get(const Board& root,const Board& b,const H* tr,int p,int d,int q,U h,int a,int beta,U now,int& v){
        if constexpr(!M)return false;
        METER(c.reads++;)
        int start=width*idx(h);
        for(int i=start;i<start+width;i++){
            auto& x=data[i];
            METER(c.scan++;if(!logs[i].touched){logs[i].touched=true;c.touched++;})
            if(!remaining<M>(x))continue;
            bool answer=x.upper<=a||x.lower>=beta;
#ifdef FAST10
            if(!answer)continue;
#endif
            int code=compatible<M>(x,root,b,tr,p,d,q,h);
            if(!code)continue;
            METER(c.match++;)
            if(!answer)return false;
            v=x.upper<=a?x.upper:x.lower;
            if constexpr(M==16)x.weight=unsigned(now);
            if constexpr(M==17)x.weight++;
            METER(c.used++;c.cross+=code==2;c.hitMore+=(v<a||v>beta);
                auto& l=logs[i];l.times++;c.older+=(l.hi>a&&l.lo<beta);)
            return true;
        }
        return false;
    }
    void put(const Board& root,const Board& b,const H* tr,int p,int d,int q,U h,int a,int beta,int v,bool exact,U begin,U end){
        if constexpr(!M)return;
        int lo=(exact||v>a)?v:-infinity,hi=(exact||v<beta)?v:infinity;
        if constexpr(M==10)hi=infinity;
        if constexpr(M==11)lo=-infinity;
        if constexpr(M==12)if(lo!=hi){METER(c.reject++;)return;}
        if constexpr(M==13){lo=down(lo);hi=up(hi);}
        if constexpr(M==23)if(d==1){METER(c.reject++;)return;}
        if constexpr(M==21)if(end-begin<6){METER(c.reject++;)return;}
        int start=width*idx(h),where=start;
        bool same=false;
        unsigned weight=0;
        if constexpr(M==14||M==16)weight=unsigned(end);
        if constexpr(M==15)weight=unsigned(d);
        if constexpr(M==17)weight=1;
        if constexpr(M==18||M==21)weight=unsigned(end-begin);
        if constexpr(M==19||M==20)weight=unsigned(end/256+16*d+(lo==hi?8:0));
        unsigned least=~0u;
        for(int i=start;i<start+width;i++){
            auto& x=data[i];
            if(remaining<M>(x)&&compatible<M>(x,root,b,tr,p,d,q,h)){where=i;same=true;break;}
            if constexpr(width>1){
                unsigned w=remaining<M>(x)?x.weight:0;
                if(w<least){least=w;where=i;}
            }
        }
        if constexpr(M==20)if(!same&&least>weight){METER(c.reject++;)return;}
        auto& x=data[where];
        METER(c.stores++;c.joins+=same;c.evict+=!same&&remaining<M>(x);
            drain(where);auto& life=logs[where];life.birth=end;life.times=0;life.lo=lo;life.hi=hi;life.price=end-begin;)
        if constexpr(M==2||M==3||M==7)same=false;
        if(same){
            METER(c.both+=((lo>x.lower&&x.upper<infinity)||(hi<x.upper&&x.lower>-infinity));
            c.merged+=(lo<hi&&x.lower<x.upper&&std::max<int>(x.lower,lo)==std::min<int>(x.upper,hi));)
            lo=std::max<int>(x.lower,lo);hi=std::min<int>(x.upper,hi);
        }else write<M>(x,b,tr,p,d,q,h);
        if(lo>hi)throw std::logic_error("interval");
        x.lower=lo;x.upper=hi;
        if constexpr(width>1)x.weight=weight;
    }
};
inline int slow(const Board& b){
    int v=0;
    for(int c=0;c<2;c++){
        auto a=b.bb[c];int score=0;
        for(int i=0;i<5;i++)score+=values[i]*std::popcount(a[i]);
        for(int f=0;f<2;f++){
            U s=a[3-f]|a[4];
            while(s)score+=std::popcount(core::geometry::trace(f,core::geometry::take(s),core::occ(b),false));
        }
        v+=b.side==c?score:-score;
    }
    return v;
}
}
