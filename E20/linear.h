#pragma once
#include "net.h"
#include "terms.h"
namespace conventional {
struct Memo{U a,b;int v;};
inline thread_local Memo memo[128]{};
template<int B,bool Terms>struct Linear{
    static constexpr int count= B==0?0:B==1?768:768*9;
    int h[16],offset;
    std::array<int,count> delta;
    struct Item{U adjacent,passed;int fixed,bonus,minor;};
    Item square[64];
    void load(const std::string& path,const std::string& expected=""){
        constexpr int bytes=48+4*(16+count);
        using neuro::require;
        std::ifstream f(path,std::ios::binary|std::ios::ate);
        require(f&&f.tellg()==bytes+64,"file size");
        f.seekg(0);
        std::vector<unsigned char> z(bytes+64);
        require(bool(f.read((char*)z.data(),bytes+64)),"model read");
        auto id=neuro::digest(z.data(),bytes);
        require(id==std::string((char*)z.data()+bytes,64)&&(expected.empty()||expected==id),"model identity");
        int header[12];std::memcpy(header,z.data(),48);
        constexpr int format[]={0x3032414a,1,B,Terms,768,1,64,64,64,26000,1};
        require(!std::memcmp(header,format,sizeof format),"model header");
        offset=header[11];
        require(offset>=-65535&&offset<=65535,"offset");
        std::memcpy(h,z.data()+48,64);
        if constexpr(B)std::memcpy(delta.data(),z.data()+112,4*count);
        for(int v:h)require(v>=-65535&&v<=65535&&(Terms||!v),"terms");
        for(int v:delta)require(v>=-65535&&v<=65535,"piece");
        neuro::identity=id;
        for(int s=0;s<64;s++){
            int f0=s%8,r=s/8;
            U file=fileA<<f0,adj=(f0?file>>1:0)|(f0<7?file<<1:0);
            square[s]={adj,(adj|file)&(r==7?U(0):~U(0)<<(8*(r+1))),
                6400+h[1]*r+h[6]*((f0==3||f0==4)&&r>=2&&r<=4)+h[11]*((f0==0||f0==7)?r-1:0),
                h[9]*(r-1)*(r-1),h[2]*(std::min(f0,7-f0)+std::min(r,7-r))+h[3]*(r>0)};
        }
    }
    inline int pawns(U a,U b) const{
        U seen=0;int score=0;
        while(a){
            int i=take(a);auto& s=square[i];
            U file=fileA<<(i%8);
            score+=s.fixed+h[7]*bool(seen&file)+h[8]*!((seen|a)&s.adjacent)+s.bonus*!(b&s.passed);
            seen|=U(1)<<i;
        }
        return score;
    }
    template<int C>inline int nonpawn(const Board& b,U occ)const{
        auto a=b.bb[C];
        auto zone=king[std::countr_zero(b.bb[1-C][5])];
        int k=std::countr_zero(a[5]),r=k/8^(C*7),f=k%8;
        int v=64*(320*std::popcount(a[1])+330*std::popcount(a[2])+500*std::popcount(a[3])+900*std::popcount(a[4]));
        v+=h[5]*(std::popcount(a[2])>=2)+h[12]*((f==3||f==4)+(r>0));
        v+=h[14]*std::popcount(core::slide(0,k,occ)|core::slide(1,k,occ));
        if(r<7)v-=h[13]*std::popcount(a[0]&(U(7)<<(8*(k/8+1-C*2)+std::clamp(f,1,6)-1)));
        auto rays=[&](U t){return h[0]*std::popcount(t)-h[15]*bool(t&zone);};
        for(U u=a[1];u;){
            int i=take(u);auto t=knight[i];
            v+=h[4]*std::popcount(t&~b.colors[C])-h[15]*bool(t&zone)+square[i^(C*56)].minor;
        }
        for(U u=a[2];u;){
            int i=take(u);v+=rays(core::slide(1,i,occ))+square[i^(C*56)].minor;
        }
        for(U u=a[3];u;){
            int i=take(u);v+=rays(core::slide(0,i,occ))+h[10]*!(a[0]&(fileA<<(i%8)));
        }
        for(U u=a[4];u;){
            int i=take(u);v+=rays(core::slide(0,i,occ)|core::slide(1,i,occ));
        }
        return v;
    }
    inline int score(const Board& b)const{
        int v=offset;
        if constexpr(Terms){
            U a=b.bb[0][0],d=b.bb[1][0];
            auto& e=memo[((a+3*d)*0x9e3779b97f4a7c15ULL)>>57];
            if(e.a!=a||e.b!=d)e={a,d,pawns(a,d)-pawns(__builtin_bswap64(d),__builtin_bswap64(a))};
            int extra=e.v+nonpawn<0>(b,core::occ(b))-nonpawn<1>(b,core::occ(b));
            v+=b.side?-extra:extra;
        }
        if constexpr(B){
            int p=b.side;
            int g=0,j=0;
            if constexpr(B==4){
                g=768*(1+neuro::Net<64,4>::bucket(b,p));
                j=768*(5+neuro::Net<64,4>::bucket(b,1-p));
            }
            for(int c:{0,1})for(int k=0;k<6;k++){
                U u=b.bb[c][k];
                if constexpr(!Terms)v+=(c==p?64:-64)*neuro::value[k]*std::popcount(u);
                while(u){
                    int s=take(u);
                    int id=(c^p)*384+64*k+(s^(p*56));
                    v+=delta[id];
                    if constexpr(B==4)v+=delta[id+g]+delta[j+(c==p?384:0)+64*k+(s^(p*56)^56)];
                }
            }
        }
        return std::clamp((v+(v<0?-32:32))/64,-26000,26000);
    }
};
}
