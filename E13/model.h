// Included inside janus::play::science after kernel initialization.
inline int dot(const int* x,int id){
#include "weights.inc"
    // Same D weights plus context residual centered at heavy=3, attacks=1.
    return dot(x,9)-(x[17]-3)*(6*x[13]+2*x[14]+x[15])-4*(x[14]-1)*(x[16]-1);
}
inline int color(const Board& b,int c,int id){
    using namespace core::geometry;
    constexpr U file=0x0101010101010101ULL;
    auto a=b.bb[c],e=b.bb[!c];
    U occupied=core::occ(b);
    int x[18]{};
    for(int i=0;i<5;++i)x[0]+=values[i]*std::popcount(a[i]);
    int k=std::countr_zero(a[5]),target=std::countr_zero(e[5]);
    U zone=king[target];
    auto rank=[&](int s){return (s^(56*c))/8;};
    for(int i=1;i<=4;++i){
        U pieces=a[i];
        while(pieces){
            int s=take(pieces),f=s%8,r=rank(s);
            U attack=i==1?knight[s]:i==2?core::slide(1,s,occupied):i==3?core::slide(0,s,occupied):
                core::slide(0,s,occupied)|core::slide(1,s,occupied);
            if(i!=1)x[1]+=std::popcount(attack);
            if(i<=2){
                x[3]+=std::min(f,7-f)+std::min(r,7-r);
                x[4]+=r>0;
            }
            if(i==1)x[5]+=std::popcount(attack&~b.colors[c]);
            if(i==3)x[11]+=!(a[0]&(file<<f));
            // Enemy pressure is subtracted in the victim's frame below.
            x[16]+=bool(attack&zone);
        }
    }
    x[6]=std::popcount(a[2])>=2;
    U pawns=a[0],seen=0;
    while(pawns){
        int s=take(pawns),r=rank(s),f=s%8;
        U here=file<<f,adj=(f?here>>1:0)|(f<7?here<<1:0);
        x[2]+=r;
        x[7]+=(f==3||f==4)&&r>=2&&r<=4;
        x[8]+=bool(seen&here);seen|=here;
        x[9]+=!(adj&a[0]);
        // Only ranks 2 through 7 can contain pawns.
        U ahead=c?(sq((s/8)*8)-1):~(sq((s/8+1)*8)-1);
        if(!(ahead&e[0]&(adj|here)))x[10]+=(r-1)*(r-1);
        if(!f||f==7)x[12]+=r-1;
    }
    x[13]=(k%8==3||k%8==4)+(rank(k)>0);
    x[15]=std::popcount(core::slide(0,k,occupied)|core::slide(1,k,occupied));
    x[17]=std::min(4,std::popcount(e[3])+2*std::popcount(e[4]));
    auto holes=[](int s,int side,U p){
        int r=s/8+(side?-1:1);
        return unsigned(r)>7?3:3-std::popcount(p&(U(7)<<(8*r+std::clamp(s%8,1,6)-1)));
    };
    x[14]=holes(k,c,a[0]);
    // Transfer the attack contribution to its victim without rescanning pieces.
    int pressure=x[16];x[16]=0;
    int own=dot(x,id);
    int g=holes(target,!c,e[0]);
    int weight=id==9?-1:id==10?3-4*g:id==11?-2:-1-4*(g-1);
    return own-pressure*weight;
}
inline int extension(const Board& b,int id){
    if(id==8){
        int m=baseline(b,0);
        return std::clamp(2*evaluate(b)-m+(baseline(b,2)-m)/2+9*((baseline(b,4)-m)/4),-26000,26000);
    }
    return std::clamp(color(b,b.side,id)-color(b,!b.side,id),-26000,26000);
}
