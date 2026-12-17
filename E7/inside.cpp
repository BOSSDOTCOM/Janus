// Buy a one-ply sorting probe at one designated root child. Rerun from scratch.
// No overlapping whole-root counterfactual improvements may be added.
#include "experiment.h"
using namespace e7;
struct Watch:NoEvents{
    struct Child{int key,lo,hi,capture,rank,n,best,reply;U cost;};
    vector<Child> rows;
    void before(const Board&,int p,int,int a,int b,int n,int i,Move m,U){
        if(!p)rows.push_back({key(m),-b,-a,m.capture,i,n,0,-1,0});
    }
    void after(int p,int k,int,int v,U first,U last,int reply){
        if(!p){
            auto&z=rows.back();need(k==z.key,"path");
            z.best=-v;z.reply=reply;z.cost=last-first;
        }
    }
};
int main(int argc,char**argv)try{
    need(argc==4,"arm d n");
    initialize();Model blank;
    cout<<"arm,group,game,d,rank,key,lo,hi,capture,legal,oldReply,newReply,baseBound,buyBound,baseLocal,buyLocal,localGain,baseRoot,buyRoot,totalGain,afterGain,rootScore\n";
    int d=stoi(argv[2]),limit=stoi(argv[3]),index=0;
    for(auto&g:read(argv[1])){
        if(index++==limit)break;
        Watch b;auto ref=solve(g.path,d,0,Skip,blank,b);
        for(auto z:b.rows){
            Watch o;auto r=solve(g.path,d,0,Skip,blank,o,false,z.key);
            auto y=o.rows.at(z.rank);
            need(r.fingerprint==ref.fingerprint&&r.answer.value==ref.answer.value&&y.key==z.key&&y.lo==z.lo&&y.hi==z.hi,"fork");
            for(int j=0;j<z.rank;j++)need(o.rows[j].cost==b.rows[j].cost&&o.rows[j].best==b.rows[j].best&&o.rows[j].key==b.rows[j].key,"prefix differs");
            auto bound=[](const auto&t){return std::clamp(t.best,t.lo,t.hi);};
            need(bound(y)==bound(z),"wrong bound");
            auto gain=(long long)ref.end.nodes-(long long)r.end.nodes;
            auto local=(long long)z.cost-(long long)y.cost;
            cout<<argv[1]<<','<<g.group<<','<<g.id<<','<<d<<','<<z.rank<<','<<z.key<<','<<z.lo<<','<<z.hi<<','<<z.capture<<','<<z.n<<','<<z.reply<<','<<y.reply<<','<<z.best<<','<<y.best<<','<<z.cost<<','<<y.cost<<','<<local<<','<<ref.end.nodes<<','<<r.end.nodes<<','<<gain<<','<<gain-local<<','<<ref.answer.value<<'\n';
        }
    }
}catch(exception&e){cerr<<e.what()<<'\n';return 1;}
