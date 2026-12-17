#pragma once
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <stdexcept>
#include <utility>
#include <iterator>
#include <cstdlib>
#include <vector>
using U=uint64_t;
using Pair=std::pair<int,int>;
using Rows=std::vector<uint16_t>;
struct Board {
    U p[2]{};
    int kingFile[2]{4,4};
    int view(int c) const {return (kingFile[c]<4) | (6*c);}
    void check() const {
        if((p[0]&p[1]) || (p[0]|p[1])>>48 || std::popcount(p[0]|p[1])>16)
            throw std::invalid_argument("outside board domain");
    }
};
struct Rule {
    // Member distances for like and unlike colors. No free functions.
    unsigned like,unlike;
    bool needsVacancy=false;
    void check() const {
        if(needsVacancy || (like|unlike)>255)
            throw std::invalid_argument("unsupported dependency or distance");
    }
    bool member(int i,int j) const {
        unsigned mask=i/48==j/48?like:unlike;
        return i%48!=j%48 && ((mask>>std::abs(i%8-j%8))&1);
    }
};
constexpr int tri(int i,int j) {
    int h=std::max(i,j);
    return h*(h-1)/2+std::min(i,j);
}
constexpr int flip(int id,int g) {
    int square=id%48;
    if(g&1) square^=7;
    if(g&2) square=8*(5-square/8)+square%8;
    return square+48*((id/48)^(g>>2));
}

// Shared ordinary helper. Both implementations get identical checked layouts.
struct Layout {
    std::array<int16_t,4560> rank;
    std::vector<Pair> inverse;
    std::array<Rows,8> action;
    int limit=0;
    std::array<int,8> witness{};
    explicit Layout(Rule r) {
        r.check();
        rank.fill(-1);
        bool edge[8][8]{};
        for(int j=1;j<96;j++) for(int i=0;i<j;i++) if(r.member(i,j)) {
            rank[tri(i,j)]=int16_t(inverse.size());
            inverse.emplace_back(i,j);
            edge[i%8][j%8]=edge[j%8][i%8]=true;
        }
        // Compile the induced action of each declared symmetry on dense ranks.
        for(int g=0;g<8;g++) for(auto [a,b]:inverse) {
            int image=index(flip(a,g),flip(b,g));
            if(image<0) throw std::invalid_argument("not closed");
            action[g].push_back(uint16_t(image));
        }
        // Maximize a color-relaxed upper envelope. Monotonicity permits filling to 16.
        std::array<int,8> n{};
        auto visit=[&](auto&& self,int f,int left,int score)->void {
            if(f==8) {
                if(score>limit) {limit=score; witness=n;}
                return;
            }
            for(int k=std::max(0,left-6*(7-f));k<=std::min(6,left);k++) {
                int gain=edge[f][f]?k*(k-1)/2:0;
                for(int h=0;h<f;h++) if(edge[f][h]) gain+=k*n[h];
                n[f]=k;
                self(self,f+1,left-k,score+gain);
            }
        };
        visit(visit,0,16,0);
    }
    int index(int i,int j) const {
        if(i<0 || j<0 || i>=96 || j>=96 || i==j) return -1;
        return rank.at(tri(i,j));
    }
};
struct Output {
    Rows rows[2];
    void put(const Layout& l,const Board& x,int i,int j) {
        int base=l.index(i,j);
        if(base<0) throw std::out_of_range("invalid pair");
        for(int c=0;c<2;c++) {
            int k=l.action.at(x.view(c)).at(base);
            if(k<0 || rows[c].size()>=size_t(l.limit))
                throw std::out_of_range("row or capacity");
            rows[c].push_back(uint16_t(k));
        }
    }
};

// Conventional color-separated bitboards and one partner traversal per dirty pawn.
struct Conventional {
    Layout l;
    U mask[96][2]{};
    explicit Conventional(Rule r):l(r) {
        for(int a=0;a<96;a++) for(int b=0;b<96;b++)
            if(r.member(a,b)) mask[a][b/48]|=U(1)<<(b%48);
    }
    static int directV0(int i,int j) {
        auto key=[](int x){return (x%8)*12+2*((x%48)/8)+x/48;};
        int a=key(i),b=key(j);
        if(a>b) std::swap(a,b);
        int f=a/12, t=a%12, u=b%12;
        if(f!=b/12) return 480+144*f+12*t+u;
        return 60*f+4*((u/2)*(u/2-1)/2+t/2)+2*(t%2)+u%2;
    }
    Output emit(const Board& x,const Board& other) const {
        Output out;
        U live[]={x.p[0],x.p[1]};
        for(int c=0;c<2;c++) for(U d=x.p[c]&~other.p[c];d;d&=d-1) {
            int s=std::countr_zero(d), i=48*c+s;
            live[c]&=~(U(1)<<s);
            for(int b=0;b<2;b++) for(U m=live[b]&mask[i][b];m;m&=m-1)
                out.put(l,x,i,48*b+std::countr_zero(m));
        }
        return out;
    }
};

enum Fault {clean,blind,twice,stale,small};
// Candidate: compile the finite edge set into 96-bit incidence masks.
struct Derived {
    using Wide=unsigned __int128;
    Layout l;
    Wide incident[96]{};
    Fault fault;
    explicit Derived(Rule r, Fault f=clean):l(r),fault(f) {
        for(auto [a,b]:l.inverse) {
            incident[a]|=Wide(1)<<b;
            incident[b]|=Wide(1)<<a;
        }
        if(f==small) l.limit=96;
    }
    static Wide bits(const Board& x) {return x.p[0]|(Wide(x.p[1])<<48);}
    static int low(Wide x) {
        return U(x)?std::countr_zero(U(x)):64+std::countr_zero(U(x>>64));
    }
    Output emit(const Board& x,const Board& other) const {
        Output out;
        Wide all=bits(x), d=all&~bits(other);
        if(fault==blind) {
            Wide occ=other.p[0]|other.p[1];
            d=all&~(occ|(occ<<48));
        }
        Wide kept=all&~d;
        while(d) {
            int a=low(d);
            d&=d-1;
            Wide eligible=fault==twice?all:(kept|d);
            for(Wide b=incident[a]&eligible;b;b&=b-1)
                out.put(l,x,a,low(b));
        }
        return out;
    }
};

struct Changes {Output removed,added;};
template<class T>
Changes change(const T& t,const Board& x,const Board& y) {
    bool skipReset=false;
    if constexpr(requires{t.fault;}) skipReset=t.fault==stale;
    x.check(); y.check();
    bool reset=!skipReset && (x.view(0)!=y.view(0) || x.view(1)!=y.view(1));
    Changes z{t.emit(x,reset?Board{}:y),t.emit(y,reset?Board{}:x)};
    for(int c=0;c<2;c++) {
        Rows& a=z.removed.rows[c]; Rows& b=z.added.rows[c];
        std::sort(a.begin(),a.end()); std::sort(b.begin(),b.end());
        if(reset) {
            Rows r,s;
            std::set_difference(a.begin(),a.end(),b.begin(),b.end(),std::back_inserter(r));
            std::set_difference(b.begin(),b.end(),a.begin(),a.end(),std::back_inserter(s));
            a.swap(r); b.swap(s);
        }
    }
    return z;
}
