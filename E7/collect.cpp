#include "experiment.h"
using namespace e7;
struct Tree:NoEvents{
    ostream* sink=nullptr;
    string id;
    struct Edge{int n,i,k,a,b,d;U start;};
    Edge edge[12]{};
    struct Child{int k,a,b,n,i,v,reply;U work;};
    vector<Child> child;
    U ranks[32]{},width[3]{},depth[12]{};
    void before(const Board&,int p,int d,int a,int b,int n,int i,Move m,U start){
        edge[p]={n,i,key(m),a,b,d,start};
    }
    void after(int p,int k,int i,int v,U before,U after,int reply){
        auto e=edge[p];
        if(!p)child.push_back({k,e.a,e.b,e.n,i,v,reply,after-before});
        if(v>=e.b)ranks[min(31,i)]++;
    }
    void finish(int p,int d,int q,int a,int b,int n,U at,U end){
        depth[d]++;width[b-a==1?0:(b-a>=64000?2:1)]++;
        if(sink)*sink<<id<<','<<at<<','<<p<<','<<d<<','<<q<<','<<a<<','<<b<<','<<n<<','<<end-at<<'\n';
    }
};
int main(int argc,char** argv)try{
    need(argc>=7,"collect arm depth eval count policies model [detail]");
    initialize();
    string arm=argv[1];int d=stoi(argv[2]),e=stoi(argv[3]),count=stoi(argv[4]);
    auto games=read(arm);
    Model model;
    if(string(argv[6])!="-")model.load(argv[6]);
    istringstream ms(argv[5]);string m;vector<int>methods;
    while(getline(ms,m,','))methods.push_back(mode(m));
    ofstream trees,roots;
    if(argc>7){
        trees.open(string(argv[7])+".tree");roots.open(string(argv[7])+".edges");
        trees<<"game,visit,ply,depth,q,alpha,beta,legal,subtree\n";
        roots<<"game,key,alpha,beta,legal,rank,score,reply,visits\n";
    }
    cout<<"arm,group,game,d,e,method,score,key,buy,prefix,token,acquire,total,qn,ev,generated,edges,cutoffs,first,hits,probes,see,scored,stand,exact,low,high,ns,"<<features<<",pv,ranks,widths,depths\n";
    int i=0;for(auto&g:games){
        if(count&&i>=count)break;
        auto b=g.path.back();
        int expected=99999;
        vector<int> proved;
        auto active=methods;
        if(i++%2)reverse(active.begin(),active.end());
        for(int p:active){
            Tree tr;tr.id=g.id;
            if(argc>7&&i<=4&&p==Skip)tr.sink=&trees;
            auto t=clock_ns();
            auto r=solve(g.path,d,e,p,model,tr,true);
            auto elapsed=clock_ns()-t;
            verify(g.path,r);
            need(g.path.back().b==b.b&&g.path.back().hash==b.hash,"restore");
            if(expected==99999)expected=r.answer.value;
            need(expected==r.answer.value,"disagreement "+g.id+" "+names[p]);
            int k=head(r.answer);
            if(find(proved.begin(),proved.end(),k)==proved.end()){
                auto m=core::rules::legal_move(b.b,k/512,(k/8)%64,k%8);
                Search cert(g.path,cap|killer|history,1,e);
                cert.path[1].b=core::play(b.b,m);
                cert.path[1].hash=core::rules::position_key(cert.path[1].b);
                NoEvents obs;Line ignored;
                int exact=-cert.visit(1,d-1,1,-infinity,infinity,false,ignored,obs);
                need(exact==expected,"wrong tied root move "+g.id);proved.push_back(k);
            }
            auto&s=r.end;
            if(argc>7&&p==Skip)for(auto z:tr.child)
                roots<<g.id<<','<<z.k<<','<<z.a<<','<<z.b<<','<<z.n<<','<<z.i<<','<<z.v<<','<<z.reply<<','<<z.work<<'\n';
            cout<<arm<<','<<g.group<<','<<g.id<<','<<d<<','<<e<<','<<names[p]<<','<<r.answer.value<<','<<head(r.answer)<<','<<r.bought<<','<<r.pre.nodes<<','<<r.fingerprint<<','<<r.mid.nodes-r.pre.nodes<<','<<s.nodes<<','<<s.qnodes<<','<<s.evals<<','<<s.generated<<','<<s.edges<<','<<s.cuts<<','<<s.first<<','<<s.hits<<','<<s.probes<<','<<s.exchanges<<','<<s.scored<<','<<s.stand<<','<<s.exact<<','<<s.low<<','<<s.high<<','<<elapsed;
            for(int x:r.x)cout<<','<<x;
            cout<<',';for(int j=0;j<r.answer.line.length;j++)cout<<r.answer.line.moves[j]<<'.';
            cout<<',';for(auto x:tr.ranks)cout<<x<<'.';
            cout<<',';for(auto x:tr.width)cout<<x<<'.';
            cout<<',';for(auto x:tr.depth)cout<<x<<'.';
            cout<<'\n';
        }
    }
    return 0;
}catch(exception&e){cerr<<e.what()<<'\n';return 1;}
