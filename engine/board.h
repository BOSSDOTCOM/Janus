#pragma once
// Orthodox chess core, adapted from E5. Initialize before parsing. Supply legal FEN
// positions and pass unmodified generated moves back to play on their parent.
#include <bit>
#include <cstdint>
#include <cstdlib>
#if defined(__BMI2__) && defined(__x86_64__) && !defined(CORE_PORTABLE)
#include <immintrin.h>
#endif
#include <charconv>
#include <limits>
#include <vector>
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
namespace geometry {
#if defined(__BMI2__) && defined(__x86_64__) && !defined(CORE_PORTABLE)
inline constexpr bool bmi2=true;
inline unsigned extract(U value,U mask){return unsigned(_pext_u64(value,mask));}
inline U deposit(unsigned value,U mask){return _pdep_u64(value,mask);}
#else
inline constexpr bool bmi2=false;
inline unsigned extract(U value,U mask){
    unsigned result=0,weight=1;
    while(mask){
        U lowest=mask&-mask;
        if(value&lowest)result|=weight;
        mask^=lowest;
        weight<<=1;
    }
    return result;
}
inline U deposit(unsigned value,U mask){
    U result=0;
    while(mask){
        U lowest=mask&-mask;
        if(value&1u)result|=lowest;
        mask^=lowest;
        value>>=1;
    }
    return result;
}
#endif
}
inline unsigned index(int f,int s,U occupancy){
    auto at=geometry::rays[f][s];
    return at.start+geometry::extract(occupancy,at.mask);
}
inline U relevant(int f,int s){return geometry::rays[f][s].mask;}
inline U slide(int f,int s,U occupancy){
#ifdef CORE_SLIDE
    CORE_SLIDE(f,s);
#endif
    return geometry::attacks[index(f,s,occupancy)];
}
inline void init(){
    using namespace geometry;
    unsigned n=0;
    for(int f=0;f<2;++f)for(int s=0;s<64;++s){
        U m=trace(f,s,0,true);
        rays[f][s]={m,n};
        unsigned size=1u<<std::popcount(m);
        if(n+size>107648)throw std::logic_error("slider table overflow");
        for(unsigned i=0;i<size;++i)attacks[n+i]=trace(f,s,deposit(i,m),false);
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
inline U checkers(const Board& b){
    return geometry::attackers(b,b.side^1,std::countr_zero(b.bb[b.side][5]),occ(b));
}
inline bool in_check(const Board& b){return checkers(b)!=0;}

// Legal generation with direct check and pin constraints. Buffer capacity 256.
// A tactical list is the full evasion list in check. Else only captures and
// promotions are emitted. An empty tactical list alone cannot prove stalemate.
template<bool FirstOnly,bool Known=false> inline int generate_internal(const Board& b,Move* buffer,bool tactical,U supplied=0){
    using namespace geometry;
#ifdef CORE_GEN_STAGE
    CORE_GEN_STAGE((FirstOnly?2:(tactical?1:0)));
#endif
#ifdef CORE_END_GEN
    struct EndStage { ~EndStage(){CORE_END_GEN();} } endStage;
#endif
    const int us=b.side,them=us^1;
    const U *own=b.bb[us],*enemy=b.bb[them];
    const U ours=b.colors[us],theirs=b.colors[them],occupied=ours|theirs;
    const int k=std::countr_zero(own[5]);
    U checks=Known ? supplied : attackers(b,them,k,occupied);
    bool narrow=tactical && !checks;
    U targets=narrow?theirs:~ours;
    int count=0;
    auto add=[&](int from,int to,int piece,int promotion,int victim,int tag){
        if(count>=256)[[unlikely]] throw std::length_error("move capacity");
#ifdef CORE_GEN_EMIT
        CORE_GEN_EMIT(piece,promotion,(victim!=6),tag);
#endif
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
#ifdef CORE_TEST
            CORE_TEST(std::popcount(d));
#endif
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
#ifdef CORE_TEST
                CORE_TEST(1);
#endif
#ifdef CORE_KING_TEST
                CORE_KING_TEST();
#endif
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
#ifdef CORE_TEST
                CORE_TEST(std::popcount(d&targets));
#endif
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
#ifdef CORE_TEST
        CORE_TEST(1);
#endif
#ifdef CORE_KING_TEST
        CORE_KING_TEST();
#endif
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
#ifdef CORE_TEST
            CORE_TEST(1);
#endif
#ifdef CORE_KING_TEST
            CORE_KING_TEST();
#endif
            if(attackers(b,them,transit,withoutKing))continue;
#ifdef CORE_KING_TEST
            CORE_KING_TEST();
#endif
            if(!attackers(b,them,dest,finalOcc)){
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

// supplied must be the exact bitset returned by checkers on this same board.
inline int generate_known(const Board& b,Move* buffer,bool tactical,U supplied){
    return generate_internal<false,true>(b,buffer,tactical,supplied);
}
inline bool exists_known(const Board& b,U supplied){
    return generate_internal<true,true>(b,nullptr,false,supplied)!=0;
}

inline Board play(const Board& b,Move move){
    using namespace geometry;
    int us=b.side,them=us^1,s=move.from,t=move.to;
    Board z=b;
    z.side=them;
    z.ep=(move.piece==0 && std::abs(t-s)==16)?(t+s)/2:-1;
    z.rights=b.rights&retain[s]&retain[t];
    if((b.full==std::numeric_limits<int>::max() && us) ||
       (b.half==std::numeric_limits<int>::max() && !move.capture && move.piece!=0))
        [[unlikely]] throw std::overflow_error("FEN counter overflow");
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
    std::string pieces,turn,castling,ep,h,f,extra;
    auto expect=[](bool valid){if(!valid)throw std::invalid_argument("invalid standard FEN");};
    expect(bool(input>>pieces>>turn>>castling>>ep>>h>>f) && !(input>>extra));
    auto number=[&](const std::string& field){
        int result=0;
        const char* end=field.data()+field.size();
        auto parsed=std::from_chars(field.data(),end,result);
        expect(field.front()>='0' && field.front()<='9' && parsed.ec==std::errc{} && parsed.ptr==end);
        return result;
    };
    b.half=number(h);
    b.full=number(f);
    expect(b.half>=0 && b.full>=1 && (turn=="w" || turn=="b"));
    b.side=turn=="b";
    int file=0,rank=7;
    const std::string letters="PNBRQKpnbrqk";
    bool digit=false;
    for(char ch:pieces){
        bool gap=ch>='1' && ch<='8';
        expect(!(digit && gap));
        digit=gap;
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
        expect(std::popcount(b.colors[side])<=16 && std::popcount(b.bb[side][0])<=8);
        expect(!(b.bb[side][0]&0xff000000000000ffULL));
    }
    int lastRight=-1;
    if(castling!="-")for(char ch:castling){
        auto i=std::string("KQkq").find(ch);
        expect(i!=std::string::npos && int(i)>lastRight);
        lastRight=int(i);
        b.rights|=1<<i;
        expect((b.bb[i/2][5]&geometry::sq(56*(i/2)+4))!=0);
        expect((b.bb[i/2][3]&geometry::sq(56*(i/2)+(i%2?0:7)))!=0);
    }
    if(ep!="-"){
        expect(ep.size()==2 && ep[0]>='a' && ep[0]<='h' && ep[1]==(b.side?'3':'6'));
        b.ep=(ep[1]-'1')*8+ep[0]-'a';
        U start=geometry::sq(b.ep+(b.side?-8:8)),victim=geometry::sq(b.ep^8);
        expect(!b.half && !(occ(b)&(start|geometry::sq(b.ep))) && (b.bb[b.side^1][0]&victim));
        Board prior=b;
        prior.bb[b.side^1][0]^=start|victim;
        prior.colors[b.side^1]^=start|victim;
        expect(!in_check(prior)); // current side could not be in check before that double push
    }
    expect(!geometry::attackers(b,b.side,std::countr_zero(b.bb[b.side^1][5]),occ(b)));
    expect(std::popcount(geometry::attackers(b,b.side^1,std::countr_zero(b.bb[b.side][5]),occ(b)))<=2);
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

// Exact history support for game-level callers. No history work in play/generate.
namespace core::rules {
inline Move legal_move(const Board& b,int from,int to,int promo=0){
    Move moves[256];
    int n=generate(b,moves);
    for(int i=0;i<n;++i)if(moves[i].from==from && moves[i].to==to && moves[i].promo==promo)return moves[i];
    throw std::invalid_argument("illegal move");
}
inline Move parse_move(const Board& b,const std::string& uci){
    auto valid=[](char file,char rank){return file>='a' && file<='h' && rank>='1' && rank<='8';};
    if((uci.size()!=4 && uci.size()!=5) || !valid(uci[0],uci[1]) || !valid(uci[2],uci[3]))
        throw std::invalid_argument("bad coordinate move");
    int promo=0;
    if(uci.size()==5){
        auto i=std::string("nbrq").find(uci[4]);
        if(i==std::string::npos)throw std::invalid_argument("bad promotion");
        promo=int(i)+1;
    }
    auto square=[&](int i){return (uci[i]-'a')+8*(uci[i+1]-'1');};
    return legal_move(b,square(0),square(2),promo);
}
inline int effective_ep(const Board& b){
    if(b.ep<0)return -1;
    int them=b.side^1;
    U victim=geometry::sq(b.ep^8);
    U candidates=geometry::pawn[them][b.ep]&b.bb[b.side][0];
    int king=std::countr_zero(b.bb[b.side][5]);
    while(candidates){
        int s=geometry::take(candidates);
        U after=(occ(b)^geometry::sq(s)^victim)|geometry::sq(b.ep);
        if(!(geometry::attackers(b,them,king,after)&~victim))return b.ep;
    }
    return -1;
}
inline bool same_position(const Board& a,const Board& b){
    if(a.side!=b.side || a.rights!=b.rights)return false;
    for(int c=0;c<2;c++)for(int p=0;p<6;p++)if(a.bb[c][p]!=b.bb[c][p])return false;
    return a.ep==b.ep || effective_ep(a)==effective_ep(b);
}
// Reproducible Zobrist terms. SplitMix64 finalization on distinct input tags.
// Equality is always verified against the board itself before counting repeats.
constexpr U term(unsigned tag){
    U z=U(0x9e3779b97f4a7c15ULL)*(U(tag)+1);
    z=(z^(z>>30))*U(0xbf58476d1ce4e5b9ULL);
    z=(z^(z>>27))*U(0x94d049bb133111ebULL);
    return z^(z>>31);
}
constexpr U piece_term(int c,int p,int s){return term((c*6+p)*64+s);}
inline U state_term(const Board& b){
    int ep=effective_ep(b);
    return term(768+b.side)^term(770+b.rights)^(ep<0?U(0):term(786+ep));
}
inline U position_key(const Board& b){
    U key=state_term(b);
    for(int c=0;c<2;c++)for(int p=0;p<6;p++){
        U sources=b.bb[c][p];
        while(sources)key^=piece_term(c,p,geometry::take(sources));
    }
    return key;
}
inline U update_key(U old,const Board& b,Move m,const Board& z){
    int us=b.side;
    U key=old^state_term(b)^state_term(z)^piece_term(us,m.piece,m.from)
           ^piece_term(us,m.promo?m.promo:m.piece,m.to);
    if(m.capture)key^=piece_term(1-us,m.victim,m.special==1?m.to+(us?8:-8):m.to);
    if(m.special==2){
        bool shortCastle=m.to>m.from;
        key^=piece_term(us,3,56*us+(shortCastle?7:0))^piece_term(us,3,56*us+(shortCastle?5:3));
    }
    return key;
}
// Sufficient material-only dead-position cases. No general fortress solver.
inline bool insufficient(const Board& b){
    if(b.bb[0][0]|b.bb[1][0]|b.bb[0][3]|b.bb[1][3]|b.bb[0][4]|b.bb[1][4])return false;
    U knights=b.bb[0][1]|b.bb[1][1],bishops=b.bb[0][2]|b.bb[1][2];
    if(knights)return !bishops && std::has_single_bit(knights);
    constexpr U dark=0xaa55aa55aa55aa55ULL;
    return !(bishops&dark) || !(bishops&~dark);
}
enum class Result { ongoing, mate, stalemate, dead_material, seventy_five, fivefold };
struct DrawClaims { bool fifty,threefold; };
struct Status {
    Result result;
    DrawClaims now;
    int occurrences;
    bool repetition_history_known;
};
class History {
    struct Frame { Board board; U key; };
    std::vector<Frame> path;
    bool complete;
    int matches(const Board& b,U key)const{
        int n=0;
        for(const Frame& f:path)if(f.key==key && same_position(f.board,b))++n;
        return n;
    }
public:
    // The caller must explicitly attest that the supplied history starts at
    // game start, or that earlier repetitions are impossible at this root.
    explicit History(const Board& root,bool history_known=false):complete(history_known){
        path.push_back({root,position_key(root)});
    }
    const Board& current()const{return path.back().board;}
    U key()const{return path.back().key;}
    std::size_t ply()const{return path.size()-1;}
    int occurrences()const{return matches(current(),key());}
    // The generated-move overload has the same input contract as play.
    void push_generated(Move m){
        Board z=play(current(),m);
        U next=update_key(key(),current(),m,z);
        path.push_back({z,next});
    }
    void push(const std::string& uci){push_generated(parse_move(current(),uci));}
    void pop(){
        if(path.size()==1)throw std::out_of_range("no earlier position");
        path.pop_back();
    }
    Status status()const{
        const Board& b=current();
        int repeated=occurrences();
        Result r=Result::ongoing;
        if(!has_legal(b))r=in_check(b)?Result::mate:Result::stalemate;
        else if(insufficient(b))r=Result::dead_material;
        else if(b.half>=150)r=Result::seventy_five;
        else if(repeated>=5)r=Result::fivefold;
        bool active=r==Result::ongoing;
        return {r,{active && b.half>=100,active && repeated>=3},repeated,
                complete || std::size_t(b.half)<=ply()};
    }
    // Claim from announcing this intended move before playing it.
    DrawClaims announced(const std::string& uci)const{
        Move m=parse_move(current(),uci);
        if(status().result!=Result::ongoing)return {false,false};
        Board z=play(current(),m);
        return {z.half>=100 && has_legal(z),matches(z,position_key(z))>=2};
    }
};
}
