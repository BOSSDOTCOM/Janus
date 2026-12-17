// Reconstruct attack geometry by walking coordinates, never using attack tables.
constexpr int pieceValue[]={100,320,330,500,900,0,0};
bool can_reach(int from,int to,int c,int kind,U occupied){
    int x=from%8,y=from/8,dx=to%8-x,dy=to/8-y;
    int u=std::abs(dx),v=std::abs(dy);
    if(!kind)return u==1 && dy==(c?-1:1);
    if(kind==1)return u*v==2;
    if(kind==5)return std::max(u,v)==1;
    if((kind==2 || (dx && dy)) && u!=v)return false;
    if(kind==3 && dx && dy)return false;
    int length=std::max(u,v);
    for(int j=1;j<length;j++)
        if(occupied & (U(1)<<(from+j*(dx+8*dy)/length)))return false;
    return true;
}
int exchange(const Board& b,U left,int turn,int target,int victim,bool presence){
    if(victim==5)return 0;
    for(int kind=0;kind<6;kind++){
        U xs=b.bb[turn][kind]&left;
        while(xs){
            int f=std::countr_zero(xs);xs&=xs-1;
            if(can_reach(f,target,turn,kind,left)){
                if(presence)return 1;
                bool promotes=kind==0 && (target/8==0||target/8==7);
                int counter=exchange(b,left^(U(1)<<f),turn^1,target,promotes?4:kind,false);
                return std::max(0,pieceValue[victim]+(promotes?800:0)-counter);
            }
        }
    }
    return 0;
}
int scalar_swap(const Board& b,Move m,bool presence=false){
    U remain=core::occ(core::play(b,m)) & ~(U(1)<<m.to);
    int response=exchange(b,remain,b.side^1,m.to,m.promo?m.promo:m.piece,presence);
    if(presence)return response;
    return pieceValue[m.victim]+(m.promo?pieceValue[m.promo]-100:0)-response;
}
std::pair<int,int> admission(int m,int depth){
    if(m<50){
        if(m==13)return {2,1};
        if(m==14)return {0,1};
        if(m==15)return {1,1};
        if(m==18)return {0,16384};
        return {0,0};
    }
    int i=m-50;
    return {i/8,i%2&&depth==1?16384:std::array<int,4>{1,4,9,25}[(i/2)%4]};
}
int floor_for(int m,int v,int a,int depth,int width){
    int x=m-20,guard=x%8/2;
    if((guard==1&&depth==1)||(guard==2&&depth>1)||(guard==3&&width!=1))return 10;
    int feature=x<8?v:x<16?a:(a==320||a==330?330:0);
    return feature/(x%2?6:2);
}
U tested_swaps=0,tested_rank=0,tested_plans=0;
void policy_checks(){
    for(int d=1;d<=7;d++)for(int m=13;m<=73;m++){
        if(m==16||m==17||(m>=44&&m<50))continue;
        if(m>=20&&m<=43){
            for(int v:{0,100,320,330,500,900,1000,1400,1800})for(int a:pieceValue)for(int w:{1,2,64000}){
                insist(floor_for(m,v,a,d,w)==allowance(m,v,a,d,w),"generated floor");tested_plans++;
            }
        }else{
            auto [kind,need]=admission(m,d);
            auto built=plan(m,d);
            insist(kind==built.type && need==built.need,"generated admission");tested_plans++;
        }
    }
}
int merit(Move m){return 16*(pieceValue[m.victim]+pieceValue[m.promo]*int(m.promo!=0))-pieceValue[m.piece];}
int expected_rank(const Search& s,const Board& b,Move m,int ply,int d,int width,int principal,int hint){
    tested_rank++;
    int k=key(m),victim=pieceValue[m.victim]+(m.promo?pieceValue[m.promo]:0),cost=pieceValue[m.piece];
    if(!d)return 32768*victim-k;
    if(k==principal)return 9000000;
    if(k==hint)return 8000000;
    bool gated=(mode>=13&&mode<=15)||mode==18||mode==19||mode>=50;
    auto [sensor,threshold]=admission(mode,d);
    if(!m.capture&&!m.promo){
        if(s.killers[ply][0]==k)return 3000000;
        if(s.killers[ply][1]==k)return 2000000;
        int h=s.hist[b.side][m.from*64+m.to];
        insist(h>=0&&h<=16384,"history range");
        return h+(gated&&mode!=19&&h>=threshold?1000000:0);
    }
    int net=scalar_swap(b,m);
    insist(net==swap_score(b,m),"swap recursion");
    tested_swaps++;
    if(gated){
        bool risk=!m.promo&&cost-victim>10;
        if(risk&&sensor==1)risk=scalar_swap(b,m,true);
        if(risk&&sensor==2)risk=net<-10;
        return merit(m)+(risk?(mode==19?-1000000:500000):4000000);
    }
    if(!mode)return 4000000+merit(m);
    if(mode==4)return 2250000+125*victim-cost+6500*net;
    int margin=0;
    switch(mode){
      case 2:margin=10;break;
      case 3:margin=victim/3;break;
      case 10:margin=9;break;
      case 11:margin=11;break;
      case 12:margin=std::clamp(victim/4+s.captureStats[m.piece][m.to][m.victim],0,450);break;
      default:if(mode>=20)margin=floor_for(mode,victim,cost,d,width);
    }
    return merit(m)+net+(net+margin<0?-1000000:4000000);
}
void order_check(const Search& s,const Board& b,int ply,int d,int width,const Ranked* a,const Move* legal,int n,int principal,int hint){
    Ranked expected[256];
    for(int i=0;i<n;i++)expected[i]={legal[i],expected_rank(s,b,legal[i],ply,d,width,principal,hint)};
    std::sort(expected,expected+n,[](auto x,auto y){return x.score==y.score?key(x.m)<key(y.m):x.score>y.score;});
    if(d && (mode==5||mode==6||mode==16||mode==17)){
        int quiet=0,bad=0;
        for(int i=0;i<n;i++){
            quiet+=expected[i].score>=4000000;
            bad+=expected[i].score>=0;
        }
        if(quiet<bad && bad<n){
            if(mode==6){
                int best=bad;
                for(int j=bad+1;j<n;j++){
                    auto m=expected[j].m,prev=expected[best].m;
                    if(merit(m)>merit(prev)||(merit(m)==merit(prev)&&key(m)<key(prev)))best=j;
                }
                for(int j=best;j>1;j--)std::swap(expected[j],expected[j-1]);
            }else{
                int at=std::min(bad,quiet+(mode==16?1:mode==17?6:3));
                for(int i=bad;i<n;i++)for(int j=i;j>at+i-bad;--j)std::swap(expected[j],expected[j-1]);
            }
        }
    }
    for(int i=0;i<n;i++){
        insist(key(expected[i].m)==key(a[i].m)&&expected[i].score==a[i].score,"ordering mismatch");
    }
}
