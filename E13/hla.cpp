// Synthetic arithmetic feasibility. No predicted chess strength.
#include "../engine/board.h"
#include <chrono>
#include <iostream>
#include <array>
using namespace core;
constexpr int R=32;
struct Vector{
    std::array<int8_t,R> v;
    int norm=0;
};
Vector rows[768];
struct Acc{
    std::array<int16_t,R> sum{};
    int norm=0;
    void edit(int k,int s){
        for(int i=0;i<R;i++)sum[i]+=s*rows[k].v[i];
        norm+=s*rows[k].norm;
    }
    int query()const{
        int v=-norm;
        for(int a:sum)v+=a*a;
        if(v%2)std::abort();
        return v/2;
    }
    bool operator==(const Acc&) const=default;
};
template<class F> void diff(const Board& a,const Board& b,F f){
    for(int i=0;i<12;i++){
        U before=a.bb[i/6][i%6],after=b.bb[i/6][i%6],d=before^after;
        while(d){
            int x=geometry::take(d);
            f(64*i+x,(after>>x&1)?1:-1);
        }
    }
}
Acc next(const Acc& a,const Board& b,const Board& c){
    Acc result=a;
    diff(b,c,[&](int k,int s){result.edit(k,s);});
    return result;
}
long long oracle(const Board& b){
    std::vector<int> list;
    diff(Board{},b,[&](int k,int){list.push_back(k);});
    long long answer=0;
    for(int i:list)for(int j:list)if(i<j)for(int k=0;k<R;k++)answer+=rows[i].v[k]*rows[j].v[k];
    return answer;
}
int main(){
    init();
    unsigned rng=13013;
    for(auto& row:rows)for(auto& x:row.v){
        rng=1664525*rng+1013904223;x=int((rng>>8)%255)-127;row.norm+=int(x)*x;
    }
    struct Edge{Board a,b;Acc parent;};
    std::vector<Edge> edges;
    std::string s;
    Board b{};
    Acc p{};
    int special[3]{},promotion=0;
    while(std::getline(std::cin,s)){
        if(s[0]=='!'){b=parse(s.substr(1));p=next({},Board{},b);continue;}
        Move m=rules::parse_move(b,s);
        special[m.special]++;promotion+=m.promo!=0;
        auto c=play(b,m);
        edges.push_back({b,c,p});
        auto a=next(p,b,c);
        if(a.query()!=oracle(c)||next(a,c,b)!=p||a!=next({},Board{},c))return 1;
        b=c;p=a;
    }
    if(!special[1]||!special[2]||!promotion)return 2;
    std::cout<<sizeof(rows)<<" "<<sizeof(p)<<" "<<edges.size()<<" "<<special[1]<<" "<<special[2]<<" "<<promotion<<"\n";
    for(int j=0;j<4;j++)for(int op=0;op<3;op++){
        long long sum=0;
        auto t=std::chrono::steady_clock::now();
        for(int r=0;r<128;r++)for(auto& e:edges){
            Acc q=op==0?next(e.parent,e.a,e.b):op==1?next({},Board{},e.b):e.parent;
            sum+=q.query();
        }
        std::cout<<op<<" "<<sum<<" "<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t).count()/double(edges.size()*128)<<"\n";
    }
}
