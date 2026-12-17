"""Derive a research fork mechanically from the immutable E7 worker."""
from pathlib import Path
p=Path('../engine/search.h').read_text()
def put(a,b):
    global p
    assert p.count(a)==1,a
    p=p.replace(a,b)
put('#include "tactical.h"','#include "../engine/tactical.h"')
put('struct Search{','''// Independent scalar ray evaluation. Same result as E7, no attack tables.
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
struct Search{
    int mode=0;
    bool scout=false;
    Extra extra{};
    int captureStats[6][64][7]{};
    int eval(const Board& b)const{return evalMode==2?ray_score(b):evalMode?positional(b):evaluate(b);}''')
put('e>1','e>2')
p=p.replace('evalMode?positional(b):evaluate(b),0','eval(b),0').replace('best=evalMode?positional(b):evaluate(b);','best=eval(b);')
put('int hint,int principal){','int hint,int principal,int depth=1,int width=1){')
put('if(flags&see){stats.exchanges++;int g=swap_score(b,m);w+=g<0?-5000000+g:g;}','''if(mode || (flags&see)){
                stats.exchanges++;
                int g=swap_score(b,m);
                if(mode==4)return 2250000+6500*g+125*v-values[m.piece];
                int budget=mode==2?10:mode==3?v/3:mode==10?9:mode==11?11:
                    mode==12?std::clamp(v/4+captureStats[m.piece][m.to][m.victim],0,450):
                    mode>=20?allowance(mode,v,values[m.piece],depth,width):0;
                bool drop=g < -budget;
                w+=g-(drop?5000000:0);
                extra.demoted+=drop;
            }''')
put('stats.qnodes+=!d;','stats.qnodes+=!d;extra.byDepth[d]++;')
put('Ranked a[256];','''if(d&&principal>=0&&hint>=0){
            extra.pvtt++;extra.agree+=principal==hint;extra.conflict+=principal!=hint;
            if(mode==9&&principal!=hint)principal=-1;
        }
        Ranked a[256];
        bool disputed=false;''')
put('rank(b,m,ply,hint,principal)','rank(b,m,ply,hint,principal,d,beta-alpha)')
put('a[i]={m,score};','a[i]={m,score};disputed|=d&&score<0;')
put('int selected=-1;', '''int pending=-1;
        if(disputed){
            extra.disputes++;
            if(mode>=5&&mode<=8){
                int j=0;
                while(j<n&&a[j].score>=0)++j;
                int begin=0;
                while(begin<j&&a[begin].score>=4000000)++begin;
                if(begin<j){
                    extra.eligible++;
                    if(mode==5){
                        // Insert all demotions after at most three quiets.
                        int at=std::min(begin+3,j);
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
        int selected=-1;''')
put('Move m=a[i].m;int k=key(m);','''if(pending>i&&stats.nodes-startNode-1>=(mode==7?8u:64u)){
                extra.alarms++;extra.wait+=stats.nodes-startNode-1;
                std::rotate(a+i,a+pending,a+n);
                pending=-1;
            }
            Move m=a[i].m;int k=key(m);''')
put('int v=-visit(ply+1,d?d-1:0,d?q:q-1,-beta,-alpha,k==principal,next,events);','''int v;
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
            }''')
put('stats.cuts++;stats.first+=searched==1;','''stats.cuts++;stats.first+=searched==1;
                extra.refute+=stats.nodes-startNode-1;extra.rankSum+=searched;
                extra.rankBins[std::min(i,5)]++;''')
Path('search.h').write_text(p)
header=Path('../E7/experiment.h').read_text().split('enum Policy')[0]
Path('games.h').write_text(header.replace('../engine/search.h','search.h').replace('namespace e7','namespace e8')+'}\n')
