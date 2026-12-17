#pragma once
// E9 finite evidence worker. One immutable played history per instance.
#include "../engine/tactical.h"
#include <vector>
#include <stdexcept>

namespace janus::full {
constexpr int cap=1, see=2, pv=4, tt=8, killer=16, history=32;
constexpr int combined=cap|pv|tt|killer|history;
constexpr int maxply=12;
struct Frame {Board b;U hash;};
using Path=std::vector<Frame>;
inline Path start(const Board& b){return {{b,core::rules::position_key(b)}};}
inline void append(Path& path,Move m){
    const auto& p=path.back();auto z=core::play(p.b,m);
    path.push_back({z,core::rules::update_key(p.hash,p.b,m,z)});
}
struct Line {int length=0; int moves[maxply]{};
    void set(int m,const Line& rest){
        length=1+rest.length;moves[0]=m;
        std::copy_n(rest.moves,rest.length,moves+1);
    }
};
struct Stats{
    U nodes=0,qnodes=0,evals=0,generated=0,edges=0,cuts=0,first=0,hits=0,probes=0,exchanges=0,scored=0,stand=0,exact=0,low=0,high=0;
};
struct Answer{int value;Line line;};
inline int positional(const Board& b){
    int v=evaluate(b);
    for(int c=0;c<2;c++){
        int p=0;
        U x=b.bb[c][0];
        while(x){
            int y=core::geometry::take(x)/8;
            p+=8*(c?7-y:y);
        }
        x=b.bb[c][1]|b.bb[c][2];
        while(x){
            int s=core::geometry::take(x);
            p+=4*(std::min(s%8,7-s%8)+std::min(s/8,7-s/8));
        }
        v+=b.side==c?p:-p;
    }
    return v;
}
// Swap list using least-valued geometric attackers. Pins and king safety after
// the first capture are deliberately approximate. Use ONLY to sort legal moves.
inline int swap_score(const Board& b,Move m){
    using namespace core::geometry;
    int gain[33]={values[m.victim]+(m.promo?values[m.promo]-100:0)};
    int piece=m.promo?m.promo:m.piece,c=b.side^1,d=0;
    U target=sq(m.to),o=(core::occ(b)&~sq(m.from))|target;
    if(m.special==1)o&=~sq(m.to^8);
    while(piece!=5){
        U a=attackers(b,c,m.to,o)&o&~target;
        if(!a)break;
        int p=0;while(!(a&b.bb[c][p]))++p;
        U src=a&b.bb[c][p];o^=src&-src;
        int bonus=(!p&&(m.to<8||m.to>=56))?800:0;
        gain[d+1]=values[piece]+bonus-gain[d];++d;
        piece=bonus?4:p;c^=1;
    }
    for(;d;--d)gain[d-1]=std::min(gain[d-1],-gain[d]);
    return gain[0];
}
struct NoEvents{
    void before(const Board&,int,int,int,int,int,int,Move,U){}
    void after(int,int,int,int,U,U,int){}
    void finish(int,int,int,int,int,int,U,U){}
};
struct Entry{U key;int move;};
struct Ranked{Move m;int score;};
// Independent scalar ray evaluation. Same result as E7, no attack tables.
inline int ray_score(const Board& b){
    int score=0;
    for(int c=0;c<2;c++)for(int kind=0;kind<5;kind++){
        U bits=b.bb[c][kind];int value=values[kind]*std::popcount(bits);
        if(kind>=2)while(bits){
            int s=core::geometry::take(bits);
            for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){
                if(!(dx||dy)||(kind==2&&!(dx&&dy))||(kind==3&&dx&&dy))continue;
                int x=s%8+dx,y=s/8+dy;
                while(unsigned(x)<8&&unsigned(y)<8){
                    value++;
                    if(core::occ(b)&(1ull<<(8*y+x)))break;
                    x+=dx;y+=dy;
                }
            }
        }
        score+=c==b.side?value:-value;
    }
    return score;
}
struct Extra{
    U scouts=0,research=0,revisits=0,probeWork=0,raises=0,alarms=0,wait=0,eligible=0,
      disputes=0,demoted=0,refute=0,rankSum=0,pvtt=0,agree=0,conflict=0,rankBins[6]{},byDepth[12]{};
};
#include "queries.h"
#ifdef E9_FAST
#define COUNT9(...) ((void)0)
#else
#define COUNT9(...) do{__VA_ARGS__;}while(false)
#endif
struct Bound {
    Board b;
    int prefix[maxply],ply=-1,d=0,q=0,e=0,lo=-infinity,hi=infinity;
};
struct Short {
    unsigned short prefix[maxply];
    int ply=-1,d=0,q=0,e=0,lo=-infinity,hi=infinity;
};
struct Evidence {
    U deferred=0,returned=0,outerProbe=0,outerRetry=0;
    U part[3]{},queries=0,reject=0,direct=0,resolved=0,known=0,stronger=0,
      saves=0,reads=0,compatible=0,used=0,stores=0,joined=0,
      narrow=0,middle=0,wide=0,firstChange=0;
};
struct Search {
    int policy=0,trail[maxply]{},phase=0,outer=0,block=0;
    std::vector<Short> small;
    bool freeze=false,certain[maxply+1]{};
    Evidence evidence{};
    std::vector<Bound> store;
    bool match(const Bound& z,int p,int d,int q)const{
        const Board& b=path[p].b;
        if(z.ply!=p||z.d!=d||z.q!=q||z.e!=evalMode||!(z.b==b))return false;
        // Even the latest future leaf cannot repeat three times in <8 reversible plies.
        return b.half+d+q<8 || std::equal(trail,trail+p,z.prefix);
    }
    int mode=0;
    bool scout=false;
    Extra extra{};
    int captureStats[6][64][7]{};
    int eval(const Board& b)const{return evalMode==2?ray_score(b):evalMode?positional(b):evaluate(b);}
    int flags,evalMode,qdepth;
    const Path& past;
    Stats stats{};
    Line previous{};
    Frame path[maxply+1];
    Entry table[2048];
    int killers[maxply][2],hist[2][4096];
    int probeKey=-1, forcedReply=-1,forceChild=-1;
    bool final=false;
    Search(Path&&,int=combined,int=1,int=0)=delete;
    explicit Search(const Path& p,int f=combined,int q=1,int e=0):flags(f),evalMode(e),qdepth(q),past(p){
        if(p.empty()||q<0||q>4||e<0||e>2)throw std::invalid_argument("full search inputs");
        path[0]=p.back();
        if(f&tt)std::fill_n(table,2048,Entry{0,-1});
        if(f&killer)for(auto& a:killers)a[0]=a[1]=-1;
        if(f&history)for(auto& a:hist)std::fill_n(a,4096,0);
    }
    bool draw(int ply)const{
        auto& [b,h]=path[ply];
        if(b.half>=100||core::rules::insufficient(b))return true;
        if(b.half<8)return false;
        int n=1;
        for(int i=ply-2;i>=ply-b.half;i-=2){
            if(i<0&&size_t(-i)>=past.size())break;
            auto& f=i>=0?path[i]:past[past.size()-1-size_t(-i)];
            if(f.hash==h&&core::rules::same_position(b,f.b)&&++n==3)return true;
        }
        return false;
    }
    int rank(const Board& b,Move m,int ply,int hint,int principal,int =1,int =1){
        int k=key(m);
        if(k==principal)return 9000000;
        if(k==hint)return 8000000;
        if((flags&cap)&&(m.capture||m.promo)){
            int v=values[m.victim]+(m.promo?values[m.promo]:0);
            bool disputed=mode==15&&!m.promo&&values[m.piece]>v+10&&
                core::geometry::attackers(b,b.side^1,m.to,core::occ(b)&~(1ull<<m.from));
            return (disputed?500000:4000000)+16*v-values[m.piece];
        }
        if(flags&killer){
            if(k==killers[ply][0])return 3000000;
            if(k==killers[ply][1])return 2000000;
        }
        int value=(flags&history)?hist[b.side][k/8]:0;
        if(mode==15&&value>0)value+=1000000;
        return value;
    }
    template<class Events> int visit(int ply,int d,int q,int alpha,int beta,bool follows,Line& line,Events& events){
        const auto& [b,h]=path[ply];
        const U startNode=stats.nodes++;
        COUNT9(stats.qnodes+=!d;extra.byDepth[d]++;evidence.part[phase]++;
            if(beta-alpha==1)evidence.narrow++;else if(beta-alpha<=64)evidence.middle++;else evidence.wide++);
        COUNT9(evidence.outerProbe+=outer==1;evidence.outerRetry+=outer==2);
        certain[ply]=true;
        if constexpr(requires{events.enter(*this,ply,d,q,alpha,beta);})events.enter(*this,ply,d,q,alpha,beta);
        const bool memo=(policy==8||policy==9||policy==10||policy==11||policy==12||policy==17||
            policy==19||(policy>=44&&policy<=67)||policy==71||policy==72||policy==73);
        Short *tiny=nullptr;
        if((policy==68||policy==69)&&d&&ply){
            if(small.empty())small.resize(1024);
            tiny=&small[h%small.size()];
            auto& z=*tiny;COUNT9(evidence.reads++);
            if(z.ply==ply&&z.d==d&&z.q==q&&z.e==evalMode&&std::equal(trail,trail+ply,z.prefix)){
                COUNT9(evidence.compatible++);
                if(z.lo>=beta||z.hi<=alpha){
                    certain[ply]=false;line.length=0;COUNT9(evidence.used++);
                    events.finish(ply,d,q,alpha,beta,0,startNode,stats.nodes);
                    return z.lo>=beta?z.lo:z.hi;
                }
            }
        }
        Bound *slot=nullptr;
        if(memo&&d&&ply&&(policy!=72||phase!=0)&&(policy!=73||d>=2)){
            COUNT9(evidence.reads++);
            if(store.empty())store.resize(1024);
            slot=&store[h%store.size()];
            if(match(*slot,ply,d,q)){
                COUNT9(evidence.compatible++);
                if(slot->lo>=beta||slot->hi<=alpha){
                    certain[ply]=false;
                    line.length=0;
                    COUNT9(evidence.used++);
                    int v=slot->lo>=beta?slot->lo:slot->hi;
                    events.finish(ply,d,q,alpha,beta,0,startNode,stats.nodes);
                    return v;
                }
            }
        }
        const int initial=alpha;
        int searched=0;line.length=0;
        auto done=[&](int v,int count){
            COUNT9(stats.low+=v<=initial;stats.high+=v>=beta;stats.exact+=initial<v&&v<beta);
            if(tiny){
                auto& z=*tiny;z.ply=ply;z.d=d;z.q=q;z.e=evalMode;
                std::copy_n(trail,ply,z.prefix);
                z.lo=certain[ply]||v>initial?v:-infinity;
                z.hi=certain[ply]||v<beta?v:infinity;
                COUNT9(evidence.stores++);
            }
            if(slot){
                auto& z=*slot;
                if(!match(z,ply,d,q)||policy==11){
                    z.b=b;z.ply=ply;z.d=d;z.q=q;z.e=evalMode;z.lo=-infinity;z.hi=infinity;
                    std::copy_n(trail,ply,z.prefix);
                }else COUNT9(evidence.joined++);
                if(certain[ply]||v>initial)z.lo=std::max(z.lo,v);
                if(certain[ply]||v<beta)z.hi=std::min(z.hi,v);
                if(z.lo>z.hi)throw std::logic_error("incompatible bounds");
                COUNT9(evidence.stores++);
            }
            if constexpr(requires{events.record(*this,ply,d,q,initial,beta,v,startNode);})
                events.record(*this,ply,d,q,initial,beta,v,startNode);
            events.finish(ply,d,q,initial,beta,count,startNode,stats.nodes);
            return v;
        };
        U checks=core::checkers(b);
        Move moves[256];
        bool horizon=!d&&!q;
        if(horizon||draw(ply)){
            if(!core::exists_known(b,checks))return done(checks?ply-mate:0,0);
            if(!horizon||draw(ply))return done(0,0);
            COUNT9(stats.evals++);return done(eval(b),0);
        }
        int n=core::generate_known(b,moves,!d,checks);
        COUNT9(stats.generated+=n);
        if(!n&&(d||checks||!core::exists_known(b,checks)))return done(checks?ply-mate:0,0);
        int best=-infinity;bool backed=false;
        if(!d&&!checks){
            COUNT9(stats.evals++);best=eval(b);backed=true;
            if(best>=beta){certain[ply]=n==0;COUNT9(stats.stand++);return done(best,n);}
            alpha=std::max(alpha,best);
        }
        int principal=(flags&pv)&&follows&&ply<previous.length?previous.moves[ply]:-1;
        int hint=-1;
        if(d&&(flags&tt)){
            auto& entry=table[h%2048];COUNT9(stats.probes++);
            if(entry.key==h&&entry.move>=0){hint=entry.move;COUNT9(stats.hits++);}
        }
        Ranked a[256];
        COUNT9(stats.scored+=n);
        for(int i=0;i<n;i++){
            Move m=moves[i];
            int score=d?rank(b,m,ply,hint,principal,d,beta-alpha):-rank_of(m);
            if(final&&ply==1&&forceChild>=0&&key(m)==forcedReply&&currentChild==forceChild)score=10000000;
            a[i]={m,score};
        }
        std::sort(a,a+n,[](const Ranked&x,const Ranked&y){
            return x.score!=y.score?x.score>y.score:key(x.m)<key(y.m);
        });
        if constexpr(requires{events.inspect(*this,b,ply,d,alpha,beta,a,n,principal,hint,startNode);})
            events.inspect(*this,b,ply,d,alpha,beta,a,n,principal,hint,startNode);
        int selected=-1,postponed=-1;
        for(int pos=0;pos<n||(pos==n&&postponed>=0);pos++){
            bool resume=pos==n;
            int i=resume?postponed:pos;
            Move m=a[i].m;int k=key(m);
            Frame& child=path[ply+1];
            child.b=core::play(b,m);
            child.hash=core::rules::update_key(h,b,m,child.b);
            if(!ply)currentChild=k;
            COUNT9(stats.edges++);searched++;
            U before=stats.nodes;
            events.before(b,ply,d,alpha,beta,n,i,m,before);
            Line next;
            trail[ply]=k;
            int v;
            int width=d&&i>0&&beta-alpha>1?query(policy,d,ply,i,alpha,beta):0;
            if(resume){
                const int old=phase,first=outer;phase=2;if(!outer)outer=2;
                COUNT9(evidence.returned++;extra.research++;stats.edges--);
                v=-visit(ply+1,d-1,q,-beta,-alpha,k==principal,next,events);
                phase=old;outer=first;
            }else if(width>0&&width<beta-alpha){
                const int old=phase;
                const int first=outer;
                if(!outer)outer=1;
                phase=1;
                COUNT9(extra.scouts++;evidence.queries++);
                v=-visit(ply+1,d-1,q,-alpha-width,-alpha,k==principal,next,events);
                bool exact=certain[ply+1];
                COUNT9(extra.probeWork+=stats.nodes-before;extra.raises+=v>alpha;
                    evidence.known+=exact;evidence.stronger+=(v<alpha||v>alpha+width);
                    evidence.reject+=v<=alpha;evidence.direct+=v>=beta;
                    evidence.resolved+=v>alpha&&v<alpha+width);
                bool insufficient=v>=alpha+width&&v<beta;
                bool skip=insufficient&&exact&&(retain(policy)||((policy==70||policy==71)&&d+q<=2));
                if constexpr(requires{events.query(*this,ply,d,i,k,alpha,beta,width,v,exact,before);})
                    events.query(*this,ply,d,i,k,alpha,beta,width,v,exact,before);
                COUNT9(evidence.saves+=skip);
                if(insufficient&&!skip&&(policy==18||policy==19)&&postponed<0&&i+1<n){
                    COUNT9(evidence.deferred++);
                    postponed=i;searched--;phase=old;outer=first;
                    events.after(ply,k,i,v,before,stats.nodes,next.length?next.moves[0]:-1);
                    continue;
                }
                if(insufficient&&!skip){
                    U mark=stats.nodes;
                    phase=2;
                    if(!first)outer=2;
                    COUNT9(extra.research++);
                    // Preserve a possible tie at the bound as an interior value.
                    int floor=policy==13?v-1:alpha;
                    v=-visit(ply+1,d-1,q,-beta,-floor,k==principal,next,events);
                    COUNT9(extra.revisits+=stats.nodes-mark);
                    (void)mark;
                }
                phase=old;outer=first;
            }else v=-visit(ply+1,d?d-1:0,d?q:q-1,-beta,-alpha,k==principal,next,events);
            events.after(ply,k,i,v,before,stats.nodes,next.length?next.moves[0]:-1);
            if(v>best){best=v;selected=k;line.set(k,next);backed=certain[ply+1];}
            else if(v==best&&!backed&&certain[ply+1]&&retain(policy)){
                backed=true;selected=k;line.set(k,next);
            }
            if(best>=beta){
                COUNT9(stats.cuts++;stats.first+=searched==1);
                if(!freeze&&!(block&1)&&d&&!m.capture&&!m.promo){
                    if((flags&killer)&&!(block&4)&&killers[ply][0]!=k){
                        killers[ply][1]=killers[ply][0];killers[ply][0]=k;
                    }
                    if((flags&history)&&!(block&8)){
                        int& z=hist[b.side][k/8];z+=d*d-(z*d*d)/16384;
                    }
                }
                break;
            }
            alpha=std::max(alpha,best);
        }
        certain[ply]=backed&&searched==n;
        if(!freeze&&!(block&2)&&(flags&tt)&&d&&selected>=0)table[h%2048]={h,selected};
        return done(best,n);
    }
    int currentChild=-1;
    template<class Events> Answer iteration(int depth,int alpha,int beta,Events& events){
        if(depth<1||depth>7||alpha>=beta||alpha< -infinity||beta>infinity)
            throw std::invalid_argument("finite root contract");
        Answer r;r.value=visit(0,depth,qdepth,alpha,beta,true,r.line,events);
        COUNT9(evidence.firstChange+=previous.length&&r.line.length&&previous.moves[0]!=r.line.moves[0]);
        previous=r.line;return r;
    }
    Answer search(int depth,int alpha=-infinity,int beta=infinity){
        NoEvents observer;return iteration(depth,alpha,beta,observer);
    }
};
}
