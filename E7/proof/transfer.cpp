#include "../experiment.h"
#include <memory>
using namespace e7;
int depth=4;

// Copy live frames only. The unused array suffix can be uninitialized.
unique_ptr<Search> clone_live(const Search& s){
    auto t=make_unique<Search>(s.past,combined,1,0);
    t->stats=s.stats; t->previous=s.previous;
    copy_n(s.path,2,t->path);copy_n(s.table,2048,t->table);
    for(int i=0;i<maxply;i++)copy_n(s.killers[i],2,t->killers[i]);
    for(int i=0;i<2;i++)copy_n(s.hist[i],4096,t->hist[i]);
    t->currentChild=s.currentChild;t->final=true;
    need(s.flags==combined&&s.evalMode==0&&s.qdepth==1&&s.probeKey==-1,"protocol");
    return t;
}
struct CaptureNode:NoEvents{
    Search* live=nullptr;
    unique_ptr<Search> snap;
    int rank=-1,child=-1,alpha=0,beta=0,first=-1,cut=-1,count=0;
    U firstVisits=0;
    bool picked=false;
    void before(const Board&,int p,int d,int a,int b,int n,int i,Move m,U){
        if(picked)return;
        if(!p){
            need(d==depth,"outer");
            rank=i+1;child=key(m);snap.reset();
        }
        if(p==1&&rank>1&&!i&&n>1){
            need(d==depth-1&&a==-infinity&&b<infinity,"target window");
            alpha=a;beta=b;first=key(m);count=n;snap=clone_live(*live);
        }
    }
    void after(int p,int k,int i,int v,U begin,U end,int){
        if(!picked&&p==1&&snap){
            if(!i)firstVisits=end-begin;
            if(v>=beta){picked=true;cut=k;}
        }
    }
};
struct Run {int value;U visits;};
U spent=0;
Run trial(const Path& path,CaptureNode& obs,int at=-1,int forced=-1){
    Search s(path);
    for(int d=1;d<depth;d++)s.search(d);
    s.final=true;s.forceChild=at;s.forcedReply=forced;
    obs.live=&s;
    auto result=s.iteration(depth,-infinity,infinity,obs);
    obs.live=nullptr;spent+=s.stats.nodes;
    return {result.value,s.stats.nodes};
}
Run probe(const Search& s,Move m,int a,int b){
    auto t=clone_live(s);
    const auto& [board,h]=t->path[1];
    auto z=core::play(board,m);
    t->path[2]={z,core::rules::update_key(h,board,m,z)};
    bool follows=s.previous.length>=2&&s.previous.moves[0]==s.currentChild&&s.previous.moves[1]==key(m);
    Line next;NoEvents none;
    int v=-t->visit(2,depth-2,1,-b,-a,follows,next,none);
    U delta=t->stats.nodes-s.stats.nodes;spent+=delta;
    return {v,delta};
}

int main(int argc,char** argv){
    need(argc==2,"one output category required");
    string run=argv[1];
    need(run=="train5"||run=="test4"||run=="replica4","fixed design");
    depth=run.back()-'0';
    int nroots=depth==4?24:16;
    initialize();auto games=e7::read(run.substr(0,run.size()-1));need(games.size()>=size_t(nroots),"sample");
    string out="proof/"+run+"/";
    ofstream rows(out+"decisions.csv"),moves(out+"replies.csv");
    need(bool(rows)&&bool(moves),"output");
    rows<<"id,group,score,base,rootRank,child,beta,prefix,first,actualCut,legal,success,top,highest,highLocal,highWhole,cheap,value,cheapLocal,cheapWhole\n";
    moves<<"id,key,exact,fullVisits,thresholdScore,nullVisits,wideScore,wideVisits\n";
    for(int j=0;j<nroots&&spent<=40000000;j++){
        auto& g=games[j];CaptureNode orig;
        auto r=trial(g.path,orig);
        rows<<g.id<<','<<g.group<<','<<r.value<<','<<r.visits;
        if(!orig.picked){rows<<",,,,,,,,,,,,,,,,\n";continue;}
        auto& s=*orig.snap;auto& b=s.path[1].b;int beta=orig.beta;
        Move list[256];
        int n=core::generate_known(b,list,false,core::checkers(b));
        need(n==orig.count,"legal count");
        struct Candidate{int value,key;U cost,wide;};
        vector<Candidate> valid;
        for(int i=0;i<n;i++){
            Move m=list[i];
            auto full=probe(s,m,-infinity,infinity);
            auto test=probe(s,m,beta-1,beta);
            auto wide=probe(s,m,orig.alpha,beta);
            bool success=full.value>=beta;
            need((test.value>=beta)==success&&(wide.value>=beta)==success,"bound discrepancy");
            if(success)valid.push_back({full.value,key(m),test.visits,wide.visits});
            if(key(m)==orig.first)need(wide.visits==orig.firstVisits,"original reply replay");
            moves<<g.id<<','<<key(m)<<','<<full.value<<','<<full.visits<<','<<test.value<<','<<test.visits<<','<<wide.value<<','<<wide.visits<<'\n';
        }
        need(!valid.empty(),"missing proof");
        auto lessCost=[](auto x,auto y){return tie(x.cost,x.key)<tie(y.cost,y.key);};
        auto cheap=*min_element(valid.begin(),valid.end(),lessCost);
        auto top=*min_element(valid.begin(),valid.end(),[&](auto x,auto y){
            return x.value==y.value?lessCost(x,y):x.value>y.value;
        });
        auto forced=[&](auto c){
            CaptureNode z;auto all=trial(g.path,z,orig.child,c.key);
            need(all.value==r.value&&z.picked&&z.child==orig.child&&z.beta==beta&&z.first==c.key&&z.cut==c.key,"forced");
            need(z.snap->stats.nodes==s.stats.nodes,"forced prefix"); need(z.firstVisits==c.wide,"forced wide");
            return all.visits;
        };
        U t=forced(top),w=forced(cheap);
        rows<<','<<orig.rank<<','<<orig.child<<','<<beta<<','<<s.stats.nodes<<','<<orig.first<<','<<orig.cut<<','<<n<<','<<valid.size()
            <<','<<top.key<<','<<top.value<<','<<top.cost<<','<<t<<','<<cheap.key<<','<<cheap.value<<','<<cheap.cost<<','<<w<<endl;
    }
    cout<<"all visits "<<spent<<'\n';
}
