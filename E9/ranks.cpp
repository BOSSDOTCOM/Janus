// Explanatory follow-up, ordinary PVS only. Never used for selection.
#include "games.h"
using namespace e8;
struct Census:NoEvents{
    struct Cell {U asks=0,retries=0,outer=0,n=0,price=0,backed=0;};
    Cell bins[8][2][2]{};
    Cell *pending[16]{};
    U mark[16]{};
    void query(const Search&s,int p,int d,int i,int,int a,int b,int w,int v,bool exact,U start){
        need(w==1&&!pending[p],"ordinary PVS");
        auto& x=bins[d][i==1][b-a>64];
        ++x.asks;
        if(v>a&&v<b)++x.retries;
        x.backed+=exact;
        if(s.outer==1){
            x.n+=s.stats.nodes-start;
            if(v>a&&v<b){
                ++x.outer;
                pending[p]=&x;
                mark[p]=s.stats.nodes;
            }
        }
    }
    void after(int p,int,int,int,U,U end,int){
        if(pending[p]){
            pending[p]->price+=end-mark[p];
            pending[p]=nullptr;
        }
    }
};
int main(){
    initialize();
    cout<<"arm,game,depth,d,second,wide,scouts,retry,backed,outerAttempts,outerProbe,outerRetry\n";
    for(string arm:{"test","replica"}) for(auto&g:read(arm)) for(int depth:{4,5}){
        Search s(g.path);s.mode=15;s.policy=1;
        Census c;
        for(int j=1;j<=depth;j++)if(j!=depth-1)s.iteration(j,-infinity,infinity,c);
        for(int d=1;d<=depth;d++)for(int r:{0,1})for(int b:{0,1}){
            auto& x=c.bins[d][r][b];
            if(x.asks)cout<<arm<<','<<g.id<<','<<depth<<','<<d<<','<<r<<','<<b<<','<<x.asks<<','<<x.retries<<','<<x.backed<<','<<x.outer<<','<<x.n<<','<<x.price<<'\n';
        }
    }
}
