"""Generate the E9 worker from the approved E8 source. Checked substitutions."""
from pathlib import Path
import hashlib
orig=Path('../E8/second.h')
assert orig.read_bytes() and hashlib.sha256(orig.read_bytes()).hexdigest()+' second.h' in Path('../E8/archive.sha256').read_text()
s=orig.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
def region(a,b,t):
    i=s.index(a);j=s.index(b,i);rep(s[i:j],t)
rep('// A bounded reference engine. No learned code, score transpositions or selective pruning.','// E9 finite evidence worker. One immutable played history per instance.')
region('#include "rules.h"','    int mode=0;',r'''#include "queries.h"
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
''')
region('            int v=values[m.victim]', '        if(flags&killer)', '''            int v=values[m.victim]+(m.promo?values[m.promo]:0);
            bool disputed=mode==15&&!m.promo&&values[m.piece]>v+10&&
                core::geometry::attackers(b,b.side^1,m.to,core::occ(b)&~(1ull<<m.from));
            return (disputed?500000:4000000)+16*v-values[m.piece];
        }
''')
region('        if((mode>=13', '        return value;', '''        if(mode==15&&value>0)value+=1000000;
''')
rep('        stats.qnodes+=!d;extra.byDepth[d]++;','''        COUNT9(stats.qnodes+=!d;extra.byDepth[d]++;evidence.part[phase]++;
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
        }''')
rep('            stats.low+=v<=initial;stats.high+=v>=beta;stats.exact+=initial<v&&v<beta;', '''            COUNT9(stats.low+=v<=initial;stats.high+=v>=beta;stats.exact+=initial<v&&v<beta);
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
            }''')
rep('        int best=-infinity;', '        int best=-infinity;bool backed=false;')
rep('best=eval(b);','best=eval(b);backed=true;')
rep('stats.stand++;','certain[ply]=n==0;COUNT9(stats.stand++);')
region('        bool disputed=false;', '        for(int i=0;i<n;i++){','        COUNT9(stats.scored+=n);\n')
rep('a[i]={m,score};disputed|=d&&score<0;','a[i]={m,score};')
region('        int pending=-1;', '        if constexpr(requires{events.inspect', '')
region('        int selected=-1;', '            Frame& child=', '''        int selected=-1,postponed=-1;
        for(int pos=0;pos<n||(pos==n&&postponed>=0);pos++){
            bool resume=pos==n;
            int i=resume?postponed:pos;
            Move m=a[i].m;int k=key(m);
''')
region('            if(final&&!ply&&k==probeKey','            events.after', '''            trail[ply]=k;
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
''')
rep('if(v>best){best=v;selected=k;line.set(k,next);}', '''if(v>best){best=v;selected=k;line.set(k,next);backed=certain[ply+1];}
            else if(v==best&&!backed&&certain[ply+1]&&retain(policy)){
                backed=true;selected=k;line.set(k,next);
            }''')
rep('if(d&&!m.capture&&!m.promo){','if(!freeze&&!(block&1)&&d&&!m.capture&&!m.promo){')
rep('if((flags&tt)&&d&&selected>=0)', '''certain[ply]=backed&&searched==n;
        if(!freeze&&!(block&2)&&(flags&tt)&&d&&selected>=0)''')
rep('        previous=r.line;return r;', '''        COUNT9(evidence.firstChange+=previous.length&&r.line.length&&previous.moves[0]!=r.line.moves[0]);
        previous=r.line;return r;''')
for x in ['stats.evals++;','stats.generated+=n;','stats.probes++;','stats.hits++;','stats.edges++;']:
    s=s.replace(x,'COUNT9('+x[:-1]+');')
region('        if(d&&principal>=0','        Ranked a[256];','')
region('                stats.cuts++;','                if(!freeze&&!(block&1)&&d&&!m.capture','                COUNT9(stats.cuts++;stats.first+=searched==1);\n')
rep('int depth=1,int width=1','int =1,int =1')
Path('search.h').write_text(s)
games=Path('../E8/secondgames.h').read_text().replace('"second.h"','"search.h"').replace('stream("data/"+arm','stream((arm=="train"||arm=="dev"||arm.starts_with("old")?"../E8/data/":"data/")+(arm.starts_with("old")?arm.substr(3):arm)')
Path('games.h').write_text(games)
