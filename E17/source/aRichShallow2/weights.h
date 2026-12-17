inline constexpr int W[18]={1,4,7,8,7,4,39,37,-25,-13,5,33,-1,-12,-9,-4,-1,0};
// Entire state is private to a search thread. Empty pawns have score zero.
struct Record14 {U w,b;int score;};
inline thread_local Record14 table14[128]{};
constexpr U lane14=0x0101010101010101ULL;
struct Square14 {
 U adjacent,ahead;
 int fixed,passed,minor;
};
constexpr Square14 describe14(int s){
 int r=s/8,f=s%8;
 U here=lane14<<f,near=(f?here>>1:0)|(f<7?here<<1:0);
 return {near,(near|here)&(r==7?0:(~U(0)<<(8*r+8))),
 100+W[2]*r+W[7]*((f==3||f==4)&&r>=2&&r<=4)+W[12]*((!f||f==7)?r-1:0),
 W[10]*(r-1)*(r-1),W[3]*(std::min(f,7-f)+std::min(r,7-r))+W[4]*(r>0)};
}
struct Map14 {
 Square14 t[64]{};
 constexpr Map14(){for(int i=0;i<64;i++)t[i]=describe14(i);}
};
inline constexpr Map14 squares14{};
inline int pawn14(U a,U b){
 U p=a,seen=0;
 int sum=0;
 while(p){
    int s=core::geometry::take(p);
    auto& v=squares14.t[s];
    U file=lane14<<(s%8);
    sum+=v.fixed+W[8]*bool(file&seen)+W[9]*!(a&v.adjacent)+(!(b&v.ahead)?v.passed:0);
    seen|=file;
 }
 return sum;
}
inline int pawnNet14(U a,U b){
 auto& e=table14[((a+3*b)*0x9e3779b97f4a7c15ULL)>>57];
 if(e.w==a&&e.b==b)return e.score;
 int score=pawn14(a,b)-pawn14(__builtin_bswap64(b),__builtin_bswap64(a));
 e={a,b,score};
 return score;
}
template<int C,bool X>inline int rest14(const Board& b,U occ){
 using namespace core::geometry;
 auto a=b.bb[C];
 int k=std::countr_zero(a[5]),r=(k^(C*56))/8,f=k%8;
 U zone=king[std::countr_zero(b.bb[1-C][5])];
 int bishops=std::popcount(a[2]);
 int y=320*std::popcount(a[1])+330*bishops+500*std::popcount(a[3])+900*std::popcount(a[4])+W[6]*(bishops>=2);
 y+=W[13]*((f==3||f==4)+(r>0))+W[15]*std::popcount(core::slide(0,k,occ)|core::slide(1,k,occ));
 // The constant 3*W[14] cancels between colors
 if(r<7)y-=W[14]*std::popcount(a[0]&(U(7)<<(8*(k/8+(C?-1:1))+std::clamp(f,1,6)-1)));
 static_assert(!X);
 auto access=[&](U x){return W[1]*std::popcount(x)-W[16]*bool(x&zone);};
 for(U p=a[1];p;){
    int s=take(p);U x=knight[s];
    y+=W[5]*std::popcount(x&~b.colors[C])-W[16]*bool(x&zone);
    if constexpr(!X)y+=squares14.t[s^(C*56)].minor;
 }
 for(U p=a[2];p;){
    int s=take(p);y+=access(core::slide(1,s,occ));
    if constexpr(!X)y+=squares14.t[s^(C*56)].minor;
 }
 for(U p=a[3];p;){
    int s=take(p);y+=access(core::slide(0,s,occ))+W[11]*!(a[0]&(lane14<<(s%8)));
 }
 for(U p=a[4];p;){
    int s=take(p);y+=access(core::slide(0,s,occ)|core::slide(1,s,occ));
 }
 return y;
}

template<int C>inline int adjustment(const Board& b,U occ){
 using namespace core::geometry;
 auto a=b.bb[C],e=b.bb[1-C];
 int k=std::countr_zero(a[5]),r=(k^(C*56))/8,f=k%8;
 int away=(f==3||f==4)+(r>0);
 int gaps=3;
 if(r<7) gaps-=std::popcount(a[0]&(U(7)<<(8*(k/8+(C?-1:1))+std::clamp(f,1,6)-1)));
 int heavy=std::min(4,std::popcount(e[3])+2*std::popcount(e[4]));
 U zone=king[k];
 int attack=0;
 for(U p=e[1];p;) attack+=bool(zone&knight[take(p)]);
 for(U p=e[2];p;) attack+=bool(zone&core::slide(1,take(p),occ));
 for(U p=e[3];p;) attack+=bool(zone&core::slide(0,take(p),occ));
 for(U p=e[4];p;){int i=take(p);attack+=bool(zone&(core::slide(0,i,occ)|core::slide(1,i,occ)));}
 return (-1)*gaps*attack+(-1)*away*heavy+(-1)*gaps*heavy;
}
template<bool X>inline int fast(const Board& b){
 U occ=core::occ(b);
 int sum=pawnNet14(b.bb[0][0],b.bb[1][0])+rest14<0,X>(b,occ)-rest14<1,X>(b,occ)+adjustment<0>(b,occ)-adjustment<1>(b,occ);
 return std::clamp(b.side?-sum:sum,-26000,26000);
}
