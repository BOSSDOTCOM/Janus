#pragma once
#include "games.h"
namespace e8{
struct Result{Answer a;Stats t;Extra e;Evidence x;U prefix;};
inline int head(const Answer& a){return a.line.length?a.line.moves[0]:-1;}
inline vector<int> methods(string text){
    vector<int> r;istringstream q(text);string a;
    while(getline(q,a,','))r.push_back(stoi(a));
    return r;
}
template<class Obs> Result run(const Game&g,int d,int method,int eval,int q,Obs& events){
    Search s(g.path,combined,q,eval);
    s.mode=method>=100&&method<104?0:15;
    const bool frozen=method>=102&&method<=109;
    s.policy=frozen?0:method>=100?method-100:method;
    for(int i=1;i<=d-2;i++)s.search(i);
    U prefix=s.stats.nodes;
    if(frozen){s.freeze=method<=105;s.policy=method%2;s.block=method>=108?2:method>=106?1:0;}
    auto a=s.iteration(d,-infinity,infinity,events);
    return {a,s.stats,s.extra,s.evidence,prefix};
}
}
