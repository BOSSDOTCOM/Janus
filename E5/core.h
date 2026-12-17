#pragma once
// E5 orthodox chess core. Initialize once before traversal. Supply legal FEN
// positions and pass unmodified generated moves back to play on their parent.
#include <bit>
#include <cstdint>
#include <cstdlib>
#include <immintrin.h>
#include <sstream>
#include <stdexcept>
#include <string>

namespace core {
using U=std::uint64_t;

struct Board {
    U bb[2][6]{};                 // white, black. P N B R Q K
    U colors[2]{};
    int side=0, rights=0, ep=-1, half=0, full=1;
    bool operator==(const Board&) const = default;
};
struct Move {
    int from,to,promo;            // promo 0 or N B R Q index
    bool capture;
    unsigned char piece,victim,special; // victim 6 none. special 1 EP, 2 castle
    bool operator==(const Move&) const = default;
};
inline U occ(const Board& b){return b.colors[0]|b.colors[1];}

namespace geometry {
struct Entry { U mask; unsigned start; };
inline Entry rays[2][64];
inline U attacks[107648];
inline U knight[64],king[64],pawn[2][64],between[64][64];
inline int retain[64];
constexpr U sq(int s){return U(1)<<s;}
inline int take(U& a){int s=std::countr_zero(a);a&=a-1;return s;}

// Adapted from our E4 scalar ray constructor. Drop the terminal square
// only from the occupancy key, never from a returned attack.
inline U trace(int f,int s,U occupied,bool key){
    U a=0;
    for(int dy=-1;dy<=1;++dy)for(int dx=-1;dx<=1;++dx){
        if((!dx&&!dy)||int(dx!=0 && dy!=0)!=f)continue;
        int x=s%8+dx,y=s/8+dy;
        while(unsigned(x)<8 && unsigned(y)<8){
            U b=sq(y*8+x);
            x+=dx;y+=dy;
            if(!key || (unsigned(x)<8 && unsigned(y)<8))a|=b;
            if(b&occupied)break;
        }
    }
    return a;
}
}
inline unsigned index(int f,int s,U occupancy){
    auto at=geometry::rays[f][s];
    return at.start+unsigned(_pext_u64(occupancy,at.mask));
}
inline U relevant(int f,int s){return geometry::rays[f][s].mask;}
inline U slide(int f,int s,U occupancy){return geometry::attacks[index(f,s,occupancy)];}
inline void init(){
    using namespace geometry;
    unsigned n=0;
    for(int f=0;f<2;++f)for(int s=0;s<64;++s){
        U m=trace(f,s,0,true);
        rays[f][s]={m,n};
        unsigned size=1u<<std::popcount(m);
        if(n+size>107648)throw std::logic_error("slider table overflow");
        for(unsigned i=0;i<size;++i)attacks[n+i]=trace(f,s,_pdep_u64(i,m),false);
        n+=size;
    }
    if(n!=107648)throw std::logic_error("slider table size");
    for(int s=0;s<64;++s){
        retain[s]=15;
        knight[s]=king[s]=pawn[0][s]=pawn[1][s]=0;
        for(int t=0;t<64;++t){
            if(t==s)continue;
            int dx=t%8-s%8,dy=t/8-s/8,ax=std::abs(dx),ay=std::abs(dy);
            if(ax*ay==2)knight[s]|=sq(t);
            if(ax<=1 && ay<=1)king[s]|=sq(t);
            if(ax==1 && ay==1)pawn[dy<0][s]|=sq(t);
            if(!ax || !ay || ax==ay){
                int step=(dx>0)-(dx<0)+8*((dy>0)-(dy<0));
                U line=0;
                for(int i=s+step;i!=t;i+=step)line|=sq(i);
                between[s][t]=line;
            }
        }
    }
    for(int c=0;c<2;++c){
        retain[56*c+4]&=~(3<<(2*c));
        retain[56*c+7]&=~(1<<(2*c));
        retain[56*c]&=~(2<<(2*c));
    }
}

namespace geometry {
inline U attackers(const Board& b,int color,int target,U occupied){
    const U* a=b.bb[color];
    return (a[0]&pawn[color^1][target]) | (a[1]&knight[target]) |
        (a[5]&king[target]) | ((a[2]|a[4])&slide(1,target,occupied)) |
        ((a[3]|a[4])&slide(0,target,occupied));
}
inline unsigned char target_type(const U* enemy,U at){
    if(enemy[0]&at)return 0;
    if(enemy[1]&at)return 1;
    if(enemy[2]&at)return 2;
    if(enemy[3]&at)return 3;
    return 4;
}
}
inline bool in_check(const Board& b){
    return geometry::attackers(b,b.side^1,std::countr_zero(b.bb[b.side][5]),occ(b))!=0;
}

// Legal generation with direct check and pin constraints. Buffer capacity 256.
// A tactical list is the full evasion list in check. Else only captures and
// promotions are emitted. An empty tactical list alone cannot prove stalemate.
template<bool FirstOnly> inline int generate_internal(const Board& b,Move* buffer,bool tactical){
    using namespace geometry;
    const int us=b.side,them=us^1;
    const U *own=b.bb[us],*enemy=b.bb[them];
    const U ours=b.colors[us],theirs=b.colors[them],occupied=ours|theirs;
    const int k=std::countr_zero(own[5]);
    U checks=attackers(b,them,k,occupied);
    bool narrow=tactical && !checks;
    U targets=narrow?theirs:~ours;
    int count=0;
    auto add=[&](int from,int to,int piece,int promotion,int victim,int tag){
        if(count>=256)[[unlikely]] throw std::length_error("move capacity");
        buffer[count++]={from,to,promotion,victim!=6,static_cast<unsigned char>(piece),
                         static_cast<unsigned char>(victim),static_cast<unsigned char>(tag)};
    };
    auto emit=[&](int from,int piece,U moves){
        while(moves){
            int to=take(moves);
            int victim=(theirs&sq(to))?target_type(enemy,sq(to)):6;
            if(piece==0 && (to<8 || to>=56)){
                for(int promo=4;promo>=1;--promo)add(from,to,piece,promo,victim,0);
            }else add(from,to,piece,0,victim,0);
        }
    };
    if(!(checks&(checks-1))){
        U ordinary=targets;
        if(checks)ordinary&=checks|between[k][std::countr_zero(checks)];
        // An enemy-only occupancy exposes the first potential pinner in
        // each direction. Store constraints only for single blockers.
        U candidates=(slide(0,k,theirs)&(enemy[3]|enemy[4])) |
                     (slide(1,k,theirs)&(enemy[2]|enemy[4]));
        U pinned=0,restriction[64];
        while(candidates){
            int pinner=take(candidates);
            U segment=between[k][pinner],blockers=segment&ours;
            if(std::has_single_bit(blockers)){
                pinned|=blockers;
                restriction[std::countr_zero(blockers)]=segment|sq(pinner);
            }
        }
        const int dir=us?-8:8;
        U pawns=own[0];
        while(pawns){
            int s=take(pawns);
            U d=pawn[us][s]&theirs;
            int t=s+dir;
            if(!(occupied&sq(t))){
                if(!narrow || t<8 || t>=56)d|=sq(t);
                if(!narrow && s/8==(us?6:1) && !(occupied&sq(t+dir)))d|=sq(t+dir);
            }
            if(pinned&sq(s))d&=restriction[s];
            U legal=narrow?d:(d&ordinary);
            if constexpr(FirstOnly){if(legal)return 1;}
            else emit(s,0,legal);
        }
        // The victim differs from the destination. Reconstruct blockers
        // and discard the captured pawn as a potential checking source.
        if(b.ep>=0){
            int target=b.ep;
            U victim=sq(target-dir);
            U src=pawn[them][target]&own[0];
            while(src){
                int s=take(src);
                U after=(occupied&~(victim|sq(s)))|sq(target);
                if(!(attackers(b,them,k,after)&~victim)){
                    if constexpr(FirstOnly)return 1;
                    else add(s,target,0,0,0,1);
                }
            }
        }
        for(int piece=1;piece<=4;++piece){
            U sources=own[piece];
            while(sources){
                int s=take(sources);
                U d=piece==1?knight[s]:
                    piece==2?slide(1,s,occupied):
                    piece==3?slide(0,s,occupied):
                    slide(0,s,occupied)|slide(1,s,occupied);
                if(pinned&sq(s))d&=restriction[s];
                if constexpr(FirstOnly){if(d&ordinary)return 1;}
                else emit(s,piece,d&ordinary);
            }
        }
    }
    // A captured unit on the destination cannot attack its own square.
    // Reverse attacks ignore occupancy of the destination itself.
    U moves=king[k]&targets,withoutKing=occupied^own[5];
    while(moves){
        int t=take(moves);
        if(!attackers(b,them,t,withoutKing)){
            if constexpr(FirstOnly)return 1;
            else emit(k,5,sq(t));
        }
    }
    int rights=(b.rights>>(2*us))&3;
    if(!checks && !narrow && rights){
        for(int flank=0;flank<2;++flank)if(rights&(1<<flank)){
            int step=flank?-1:1,rook=56*us+(flank?0:7);
            int transit=k+step,dest=k+2*step;
            if(!(own[3]&sq(rook)) || (between[k][rook]&occupied))continue;
            U finalOcc=(withoutKing^sq(rook))|sq(transit)|sq(dest);
            if(!attackers(b,them,transit,withoutKing) && !attackers(b,them,dest,finalOcc)){
                if constexpr(FirstOnly)return 1;
                else add(k,dest,5,0,6,2);
            }
        }
    }
    return count;
}

inline int generate(const Board& b,Move* buffer,bool tactical=false){
    return generate_internal<false>(b,buffer,tactical);
}
inline bool has_legal(const Board& b){return generate_internal<true>(b,nullptr,false)!=0;}

inline Board play(const Board& b,Move move){
    using namespace geometry;
    int us=b.side,them=us^1,s=move.from,t=move.to;
    Board z=b;
    z.side=them;
    z.ep=(move.piece==0 && std::abs(t-s)==16)?(t+s)/2:-1;
    z.rights=b.rights&retain[s]&retain[t];
    z.half=(move.capture || move.piece==0)?0:b.half+1;
    z.full=b.full+us;
    z.bb[us][move.piece]^=sq(s);
    z.bb[us][move.promo?move.promo:move.piece]|=sq(t);
    z.colors[us]^=sq(s)|sq(t);
    if(move.capture){
        U victim=sq(move.special==1?(t^8):t);
        z.bb[them][move.victim]^=victim;
        z.colors[them]^=victim;
    }
    if(move.special==2){
        U rook=sq(56*us+(t>s?7:0))|sq((t+s)/2);
        z.bb[us][3]^=rook;
        z.colors[us]^=rook;
    }
    return z;
}

inline Board parse(std::string raw){
    Board b;
    std::istringstream input(raw);
    std::string pieces,turn,castling,ep;
    auto expect=[](bool valid){if(!valid)throw std::invalid_argument("invalid standard FEN");};
    expect(bool(input>>pieces>>turn>>castling>>ep>>b.half>>b.full));
    expect(b.half>=0 && b.full>=1 && (turn=="w" || turn=="b"));
    b.side=turn=="b";
    int file=0,rank=7;
    const std::string letters="PNBRQKpnbrqk";
    for(char ch:pieces){
        if(ch=='/'){expect(file==8 && rank>0);--rank;file=0;continue;}
        if(ch>='1' && ch<='8'){file+=ch-'0';expect(file<=8);continue;}
        auto code=letters.find(ch);
        expect(code!=std::string::npos && file<8);
        U at=geometry::sq(rank*8+file++);
        b.bb[code/6][code%6]|=at;
        b.colors[code/6]|=at;
    }
    expect(file==8 && rank==0);
    for(int side=0;side<2;++side){
        expect(std::has_single_bit(b.bb[side][5]));
        expect(!(b.bb[side][0]&0xff000000000000ffULL));
    }
    if(castling!="-")for(char ch:castling){
        auto i=std::string("KQkq").find(ch);
        expect(i!=std::string::npos);
        b.rights|=1<<i;
        expect((b.bb[i/2][5]&geometry::sq(56*(i/2)+4))!=0);
        expect((b.bb[i/2][3]&geometry::sq(56*(i/2)+(i%2?0:7)))!=0);
    }
    if(ep!="-"){
        expect(ep.size()==2 && ep[0]>='a' && ep[0]<='h' && ep[1]==(b.side?'3':'6'));
        b.ep=(ep[1]-'1')*8+ep[0]-'a';
        expect(!(occ(b)&geometry::sq(b.ep)) && (b.bb[b.side^1][0]&geometry::sq(b.ep^8)));
    }
    return b;
}
inline std::string fen(const Board& b){
    std::string out;
    for(int r=7;r>=0;--r){
        int empty=0;
        for(int f=0;f<8;++f){
            U square=geometry::sq(r*8+f);
            if(!(square&occ(b))){++empty;continue;}
            if(empty)out+=char('0'+empty);
            empty=0;
            int c=bool(b.colors[1]&square);
            for(int p=0;p<6;++p)if(b.bb[c][p]&square)out+="PNBRQKpnbrqk"[6*c+p];
        }
        if(empty)out+=char('0'+empty);
        if(r)out+='/';
    }
    out+=b.side?" b ":" w ";
    if(!b.rights)out+='-';
    for(int i=0;i<4;i++)if(b.rights&(1<<i))out+="KQkq"[i];
    out+=' ';
    if(b.ep<0)out+='-';
    else {out+=char('a'+b.ep%8);out+=char('1'+b.ep/8);}
    return out+" "+std::to_string(b.half)+" "+std::to_string(b.full);
}
}
