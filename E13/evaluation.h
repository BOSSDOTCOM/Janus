namespace science {
inline int baseline(const Board& b,int mask){
    int total=0;
    for(int c=0;c<2;++c){
        auto a=b.bb[c];
        int s=0;
        for(int i=0;i<5;i++)s+=values[i]*std::popcount(a[i]);
        if(mask&1)for(int f=0;f<2;f++){
            U x=a[3-f]|a[4];
            while(x)s+=count_table[core::index(f,core::geometry::take(x),core::occ(b))];
        }
        if(mask&2){
            U x=a[0];
            while(x)s+=8*((core::geometry::take(x)^(c*56))/8);
        }
        if(mask&4){
            U x=a[1]|a[2];
            while(x){
                int p=core::geometry::take(x);
                s+=4*(std::min(p%8,7-p%8)+std::min(p/8,7-p/8));
            }
        }
        total+=c==b.side?s:-s;
    }
    return total;
}
#ifdef MODEL_READY
#include "model.h"
#endif
inline int value(const Board& b,int id){
#ifdef MODEL_READY
    if(id>=8)return extension(b,id);
#endif
    return baseline(b,id);
}
}
