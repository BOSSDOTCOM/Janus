#pragma once
#include "metrics.h"
#include <iostream>
#include <fstream>
#include <vector>
#include <unordered_map>
#include <numeric>
#include <utility>
using namespace std;
struct Ref{int a,b,m,n,t,u;bool check;};
unordered_map<string,Ref> refs;
struct Counts{int score=0,nodes=0,cut=0,eval=0; bool operator==(const Counts&)const=default;};
struct Root{
    string split,group,id;
    Board b;
    Counts expected[3];
    vector<int> tape[3];
};
inline void require(bool ok,const string&why){if(!ok)throw runtime_error(why);}
inline string uci(Move m){
    string y;
    for(int i:{m.from,m.to}){y+=char('a'+i%8);y+=char('1'+i/8);}
    if(m.promo)y+=" nbrq"[m.promo];
    return y;
}
void logEdge(const Board&p,Move m,const Board&b){
    static ofstream file("edges.txt");
    file<<fen(p)<<'|'<<uci(m)<<'|'<<fen(b)<<'\n';
}
inline string sortedset(const Board&b,bool tactical=false){
    Move a[256];vector<string> v;
    int n=generate(b,a,tactical);
    for(int i=0;i<n;i++)v.push_back(uci(a[i]));
    sort(v.begin(),v.end());string s;
    for(auto&z:v){if(!s.empty())s+=',';s+=z;}
    return s;
}
void loadrefs(){
    ifstream file("positions.txt");
    string line;
    while(getline(file,line)){
        string pos,legal,values;
        istringstream ss(line);
        getline(ss,pos,'|');getline(ss,legal,'|');getline(ss,values,'|');
        replace(values.begin(),values.end(),',',' ');
        Ref r;istringstream v(values);
        v>>r.a>>r.b>>r.m>>r.n>>r.t>>r.u;ss>>r.check;
        assert(!v.fail()&&!ss.fail());
        Board b=core::parse(pos);
        require(fen(b)==pos&&in_check(b)==r.check&&has_legal(b)==!legal.empty(),"state "+pos);
        auto found=sortedset(b);
        require(found==legal,"legal "+pos+" expected "+legal+" native "+found);
        Move moves[256];int n=generate(b,moves);
        vector<string> sub;
        for(int i=0;i<n;i++)if(r.check||moves[i].capture||moves[i].promo)sub.push_back(uci(moves[i]));
        sort(sub.begin(),sub.end());string t;
        for(auto&s:sub){if(!t.empty())t+=',';t+=s;}
        require(sortedset(b,true)==t,"tactical generation "+pos);
        for(int c=0;c<2;c++){
            Tot actual{};
            for(int f=0;f<2;f++){
                U x=pieces(b,f,c);
                while(x)actual.add(emit<3>(core::slide(f,take(x),occ(b)),b.colors[c],b.colors[1-c]));
            }
            require(actual==(c?Tot{r.b,r.n,r.u}:Tot{r.a,r.m,r.t}),"observation "+pos);
        }
        refs.emplace(pos,r);
    }
    require(!refs.empty(),"positions missing");
    cerr<<"all legal sets and per-color reductions "<<refs.size()<<" PASS\n";
}
Ref reference(const Board&b){
    auto name=fen(b);
    auto it=refs.find(name);
    require(it!=refs.end(),"unknown state "+name);
    return it->second;
}
int key(Move m){return m.from*512+m.to*8+m.promo;}
constexpr int value[7]={100,320,330,500,900,0,0};
inline int priority(Move m){return key(m)-32768*(value[m.victim]+(m.promo?value[m.promo]:0));}
inline int material(const Board&b){
    int a=0;
    for(int j=0;j<5;j++)a+=value[j]*(popcount(b.bb[0][j])-popcount(b.bb[1][j]));
    return a;
}
struct Work{int nodes=0,captures=0,asked=0,none=0,promos=0,castle=0,ep=0,stationary=0;};
struct Frame{Memo memo;Rays geom;};
inline bool asks(Move m){return m.capture||m.promo||((key(m)*2654435761u)>>30)==0;}
inline U stamp(const Board&b){
    // Force every child board's occupancy, color and special fields live across lazy requests.
    return b.colors[0]^(b.colors[1]*31u)^U(b.rights*65+b.ep+1);
}
template<int M,bool V> U mixed(const Board&root,bool partial,Work &w){
    constexpr bool fusion=M>=Separate;
    Frame rf;Tot t{};
    if constexpr(fusion)t=fuse<M,3>(root,nullptr,nullptr,&rf.geom);
    else if(M!=Blank)t.a=initCount<M,false>(root,rf.memo);
    auto verify=[](const Board&z,Tot a,bool query,int req){
        auto r=reference(z);
        Tot want{r.a+r.b,req&1?r.m+r.n:0,req&2?r.t+r.u:0};
        require(!query||a==want,"wrong metric "+string(names[M])+" "+fen(z));
    };
    if constexpr(V){w.nodes++;w.asked++;verify(root,t,M!=Blank,fusion?3:0);}
    auto encode=[](Tot z){return U(z.a+512*z.m+262144*z.t);};
    U hash=encode(t)+stamp(root);
    auto visit=[&](const Board&p,Move m,Frame&before,Frame&after,bool keep,bool many){
        Board z=play(p,m);
        if constexpr(V&&M==Full)logEdge(p,m,z);
        bool demand=!partial||asks(m);
        int req=fusion?((!m.capture?1:0)|(m.capture||m.promo?2:0)):0;
        Tot cur{};
        if constexpr(fusion){
            Rays *next=keep?&after.geom:nullptr;
            if(req==1)cur=fuse<M,1>(z,&p,&before.geom,next);
            else if(req==2)cur=fuse<M,2>(z,&p,&before.geom,next);
            else cur=fuse<M,3>(z,&p,&before.geom,next);
        }else if(M!=Blank&&(demand||(keep&&cached<M>))){
            cur.a=update<M,false>(p,z,m,before.memo,after.memo,keep,many);
        }
        if constexpr(V){
            verify(z,cur,M!=Blank&&(demand||(keep&&cached<M>)),req);
            w.nodes++;w.asked+=demand;w.captures+=m.capture;w.promos+=!!m.promo;
            w.castle+=m.special==2;w.ep+=m.special==1;
            bool change=false;
            for(int f=0;f<2;f++){
                U both=sources(p,f)&sources(z,f)&~((1ull<<m.from)|(1ull<<m.to));
                while(both){int s=take(both);change|=core::slide(f,s,occ(p))!=core::slide(f,s,occ(z));}
            }
            w.stationary+=change;
        }
        hash=hash*1000003+stamp(z)+(demand?encode(cur):0);
        return z;
    };
    Move moves[256],replies[256];
    int n=generate(root,moves),first=99999,second=99999;
    bool any=false;
    for(int i=0;i<n;i++){
        any|=moves[i].capture;
        int v=key(moves[i]);
        if(v<first){second=first;first=v;}else second=min(v,second);
    }
    if(V)w.none+=!any;
    for(int i=0;i<n;i++){
        Frame cf;
        bool extend=key(moves[i])<=second;
        Board child=visit(root,moves[i],rf,cf,extend,n>=8);
        if(!extend)continue;
        int size=generate(child,replies);
        for(int j=0;j<size;j++){
            Frame empty;
            visit(child,replies[j],cf,empty,false,size>=8);
        }
        if constexpr(V)require(child==play(root,moves[i]),"child restoration");
    }
    return hash;
}
template<int M,bool V> int search(const Board&b,const Board*parent,Move move,const Memo*pre,int left,int ply,int alpha,int beta,Counts& stats,vector<int>&tape,bool many){
    stats.nodes++;
    bool check=in_check(b);
    Move list[256];int n=0;
    if(left)n=generate(b,list,true);
    if(!n&&((left&&check)||!has_legal(b)))return check?-30000+ply:0;
    Memo memo;
    bool eval=!left||!check;
    int best=-32000;
    if(eval||(cached<M>&&left)){
        int a=0;
        if constexpr(M==Blank){
            a=tape[stats.eval];
        }else if constexpr(cached<M>){
            a=ply?update<M,true>(*parent,b,move,*pre,memo,left>0,many):initCount<M,true>(b,memo);
        }else a=rebuild<M,true>(b,memo);
        if constexpr(V){
            auto r=reference(b);require(a==r.a-r.b,"search metric "+string(names[M])+" "+fen(b));
            if(M==Full&&eval)tape.push_back(a);
        }
        if(eval){
            stats.eval++;
            best=(b.side?-1:1)*(material(b)+a);
            if(!left)return best;
            if(best>=beta){stats.cut++;return best;}
            alpha=max(alpha,best);
        }
    }
    // Stable insertion sort by tactical benefit then numeric coordinate key.
    for(int i=1;i<n;i++){
        Move v=list[i];int j=i;
        while(j&&priority(list[j-1])>priority(v)){list[j]=list[j-1];--j;}
        list[j]=v;
    }
    for(int i=0;i<n;i++){
        auto m=list[i];Board child=play(b,m);
        if constexpr(V&&M==Full)logEdge(b,m,child);
        if constexpr(V)reference(child);
        int score=-search<M,V>(child,&b,m,&memo,left-1,ply+1,-beta,-alpha,stats,tape,n>=3);
        if constexpr(V)require(child==play(b,m),"stack restoration");
        best=max(best,score);
        if(best>=beta){stats.cut++;break;}
        alpha=max(alpha,best);
    }
    return best;
}
template<int M,bool V> __declspec(noinline) U runone(Root&r,int task,Work &w){
    if constexpr(M>=Separate)return mixed<M,V>(r.b,false,w);
    if(task<2)return mixed<M,V>(r.b,task==1,w);
    Counts stats;int i=task-2;
    if constexpr(V)reference(r.b);
    stats.score=search<M,V>(r.b,nullptr,Move{},nullptr,i==0?2:4,0,i==2?-1:-32000,i==2?0:32000,stats,r.tape[i],false);
    if constexpr(V){
        auto e=r.expected[i];
        if(!(stats==e)){
            cerr<<r.id<<" task "<<task<<" "<<stats.score<<" "<<stats.nodes<<" "<<stats.cut<<" "<<stats.eval
                <<" expected "<<e.score<<" "<<e.nodes<<" "<<e.cut<<" "<<e.eval<<'\n';
            throw runtime_error("score mismatch");
        }
    }
    return U(stats.score+32000)+65536ull*(stats.nodes+1000003ull*stats.cut+100000000003ull*stats.eval);
}
