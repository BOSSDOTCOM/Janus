#pragma once
#include "secondgames.h"
namespace e8 {
struct Result{Answer a;Stats t;Extra e;U prefix;};
inline int head(const Answer& a){return a.line.length?a.line.moves[0]:-1;}
template<class Obs>
Result run(const Game&g,int d,int method,int eval,bool scout,Obs& events){
    Search s(g.path,combined,1,eval);
    s.mode=method%100;s.scout=scout;
    for(int i=1;i<d;i++)if(i!=d-1||method>=100)s.search(i);
    U prefix=s.stats.nodes;s.final=true;
    auto a=s.iteration(d,-infinity,infinity,events);
    return {a,s.stats,s.extra,prefix};
}
inline void verify(const Game&g,const Result&r){
    auto b=g.path.back().b;
    for(int j=0;j<r.a.line.length;j++){
        int k=r.a.line.moves[j];
        b=core::play(b,core::rules::legal_move(b,k/512,(k/8)%64,k%8));
    }
    need(r.a.line.length>0,"empty root");
}
inline void certificate(const Game&g,int d,int ev,int k,int value){
    Search s(g.path,cap|killer|history,1,ev==2?0:ev);
    auto& b=g.path.back().b;
    auto m=core::rules::legal_move(b,k/512,(k/8)%64,k%8);
    s.path[1].b=core::play(b,m);
    s.path[1].hash=core::rules::position_key(s.path[1].b);
    NoEvents obs;Line line;
    int v=-s.visit(1,d-1,1,-infinity,infinity,false,line,obs);
    need(v==value,"child value "+g.id);
}
inline vector<int> methods(string text){
    vector<int> r;istringstream q(text);string a;
    while(getline(q,a,','))r.push_back(stoi(a));
    return r;
}
}
