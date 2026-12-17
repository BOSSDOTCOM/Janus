#pragma once
// A bounded reference engine. No learned code, score transpositions or selective pruning.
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
#include "rules.h"
#include "admission.h"
struct Search{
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
    int rank(const Board& b,Move m,int ply,int hint,int principal,int depth=1,int width=1){
        int k=key(m);
        if(k==principal)return 9000000;
        if(k==hint)return 8000000;
        if((flags&cap)&&(m.capture||m.promo)){
            int v=values[m.victim]+(m.promo?values[m.promo]:0);
            int w=16*v-values[m.piece];
            if((mode>=13&&mode<=15)||mode==18||mode==19||mode>=50){
                auto planNow=plan(mode,depth);
                bool risky=!m.promo&&values[m.piece]>v+10;
                if(risky&&planNow.type==1)
                    risky=core::geometry::attackers(b,b.side^1,m.to,core::occ(b)&~(1ull<<m.from));
                if(risky&&planNow.type==2){stats.exchanges++;risky=swap_score(b,m)<-10;}
                if(risky){
                    extra.demoted++;
                    return (mode==19?-1000000:500000)+w;
                }
                return 4000000+w;
            }
            if(mode || (flags&see)){
                stats.exchanges++;
                int g=swap_score(b,m);
                if(mode==4)return 2250000+6500*g+125*v-values[m.piece];
                int budget=mode==2?10:mode==3?v/3:mode==10?9:mode==11?11:
                    mode==12?std::clamp(v/4+captureStats[m.piece][m.to][m.victim],0,450):
                    mode>=20?allowance(mode,v,values[m.piece],depth,width):0;
                bool drop=g < -budget;
                w+=g-(drop?5000000:0);
                extra.demoted+=drop;
            }
            return 4000000+w;
        }
        if(flags&killer){
            if(k==killers[ply][0])return 3000000;
            if(k==killers[ply][1])return 2000000;
        }
        int value=(flags&history)?hist[b.side][k/8]:0;
        if((mode>=13&&mode<=15)||mode==18||mode>=50){
            if(value>=plan(mode,depth).need)value+=1000000;
        }
        return value;
    }
    template<class Events> int visit(int ply,int d,int q,int alpha,int beta,bool follows,Line& line,Events& events){
        const auto& [b,h]=path[ply];
        const U startNode=stats.nodes++;
        stats.qnodes+=!d;extra.byDepth[d]++;
        const int initial=alpha;
        int searched=0;line.length=0;
        auto done=[&](int v,int count){
            stats.low+=v<=initial;stats.high+=v>=beta;stats.exact+=initial<v&&v<beta;
            events.finish(ply,d,q,initial,beta,count,startNode,stats.nodes);
            return v;
        };
        U checks=core::checkers(b);
        Move moves[256];
        bool horizon=!d&&!q;
        if(horizon||draw(ply)){
            if(!core::exists_known(b,checks))return done(checks?ply-mate:0,0);
            if(!horizon||draw(ply))return done(0,0);
            stats.evals++;return done(eval(b),0);
        }
        int n=core::generate_known(b,moves,!d,checks);
        stats.generated+=n;
        if(!n&&(d||checks||!core::exists_known(b,checks)))return done(checks?ply-mate:0,0);
        int best=-infinity;
        if(!d&&!checks){
            stats.evals++;best=eval(b);
            if(best>=beta){stats.stand++;return done(best,n);}
            alpha=std::max(alpha,best);
        }
        int principal=(flags&pv)&&follows&&ply<previous.length?previous.moves[ply]:-1;
        int hint=-1;
        if(d&&(flags&tt)){
            auto& entry=table[h%2048];stats.probes++;
            if(entry.key==h&&entry.move>=0){hint=entry.move;stats.hits++;}
        }
        if(d&&principal>=0&&hint>=0){
            extra.pvtt++;extra.agree+=principal==hint;extra.conflict+=principal!=hint;
            if(mode==9&&principal!=hint)principal=-1;
        }
        Ranked a[256];
        bool disputed=false;
        stats.scored+=n;
        for(int i=0;i<n;i++){
            Move m=moves[i];
            int score=d?rank(b,m,ply,hint,principal,d,beta-alpha):-rank_of(m);
            if(final&&ply==1&&forceChild>=0&&key(m)==forcedReply&&currentChild==forceChild)score=10000000;
            a[i]={m,score};disputed|=d&&score<0;
        }
        std::sort(a,a+n,[](const Ranked&x,const Ranked&y){
            return x.score!=y.score?x.score>y.score:key(x.m)<key(y.m);
        });
        int pending=-1;
        if(disputed){
            extra.disputes++;
            if((mode>=5&&mode<=8)||mode==16||mode==17){
                int j=0;
                while(j<n&&a[j].score>=0)++j;
                int begin=0;
                while(begin<j&&a[begin].score>=4000000)++begin;
                if(begin<j){
                    extra.eligible++;
                    if(mode==5||mode==16||mode==17){
                        // Insert all demotions after at most three quiets.
                        int at=std::min(begin+(mode==16?1:mode==17?6:3),j);
                        std::rotate(a+at,a+j,a+n);
                    }else if(mode==6){
                        // Best conventional demoted capture gets an early slot.
                        auto mv=[](Move m){return 16*(values[m.victim]+(m.promo?values[m.promo]:0))-values[m.piece];};
                        int t=j;
                        for(int z=j+1;z<n;z++)
                            if(mv(a[z].m)>mv(a[t].m)||(mv(a[z].m)==mv(a[t].m)&&key(a[z].m)<key(a[t].m)))t=z;
                        int at=std::min(1,j);
                        std::rotate(a+at,a+t,a+t+1);
                    }else pending=j;
                }
            }
        }
        if constexpr(requires{events.inspect(*this,b,ply,d,alpha,beta,a,n,principal,hint,startNode);})
            events.inspect(*this,b,ply,d,alpha,beta,a,n,principal,hint,startNode);
        int selected=-1;
        for(int i=0;i<n;i++){
            if(pending>i&&stats.nodes-startNode-1>=(mode==7?8u:64u)){
                extra.alarms++;extra.wait+=stats.nodes-startNode-1;
                std::rotate(a+i,a+pending,a+n);
                pending=-1;
            }
            Move m=a[i].m;int k=key(m);
            Frame& child=path[ply+1];
            child.b=core::play(b,m);
            child.hash=core::rules::update_key(h,b,m,child.b);
            if(!ply)currentChild=k;
            stats.edges++;searched++;
            U before=stats.nodes;
            events.before(b,ply,d,alpha,beta,n,i,m,before);
            Line next;
            if(final&&!ply&&k==probeKey&&d>=3){
                visit(1,1,0,-infinity,infinity,false,next,events);
            }
            int v;
            if(scout&&d&&i>0&&beta-alpha>1){
                extra.scouts++;
                v=-visit(ply+1,d-1,q,-alpha-1,-alpha,k==principal,next,events);
                extra.probeWork+=stats.nodes-before;
                if(v>alpha)extra.raises++;
                if(v>alpha&&v<beta){
                    U mark=stats.nodes;
                    extra.research++;
                    v=-visit(ply+1,d-1,q,-beta,-alpha,k==principal,next,events);
                    extra.revisits+=stats.nodes-mark;
                }
            }else v=-visit(ply+1,d?d-1:0,d?q:q-1,-beta,-alpha,k==principal,next,events);
            if(mode==12&&d&&m.capture){
                int& h=captureStats[m.piece][m.to][m.victim];
                h=std::clamp(h+(v>=beta?d*d*4:-d),-250,250);
            }
            events.after(ply,k,i,v,before,stats.nodes,next.length?next.moves[0]:-1);
            if(v>best){best=v;selected=k;line.set(k,next);}
            if(best>=beta){
                stats.cuts++;stats.first+=searched==1;
                extra.refute+=stats.nodes-startNode-1;extra.rankSum+=searched;
                extra.rankBins[std::min(i,5)]++;
                if(d&&!m.capture&&!m.promo){
                    if((flags&killer)&&killers[ply][0]!=k){
                        killers[ply][1]=killers[ply][0];killers[ply][0]=k;
                    }
                    if(flags&history){
                        int& z=hist[b.side][k/8];z+=d*d-(z*d*d)/16384;
                    }
                }
                break;
            }
            alpha=std::max(alpha,best);
        }
        if((flags&tt)&&d&&selected>=0)table[h%2048]={h,selected};
        return done(best,n);
    }
    int currentChild=-1;
    template<class Events> Answer iteration(int depth,int alpha,int beta,Events& events){
        if(depth<1||depth>7||alpha>=beta||alpha< -infinity||beta>infinity)
            throw std::invalid_argument("finite root contract");
        Answer r;r.value=visit(0,depth,qdepth,alpha,beta,true,r.line,events);
        previous=r.line;return r;
    }
    Answer search(int depth,int alpha=-infinity,int beta=infinity){
        NoEvents observer;return iteration(depth,alpha,beta,observer);
    }
};
}
