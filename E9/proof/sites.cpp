// Build this file by itself. Run with E8 as current working directory.
// No change to Janus search code. A single sorted reply list can be rotated
// by the existing E8 observer hook. Exit triggers refer to its first call.
#include "../../E8/secondrun.h"
#include <memory>
using namespace e8;

namespace {
struct Inputs {
    int d, pvs;
    const Game& game;
    string id()const{return game.id+","+to_string(d)+","+to_string(pvs);}
};
unique_ptr<Search> copyEntry(const Search& s){
    auto x=make_unique<Search>(s.past);
    need(s.evalMode==0 && s.mode==15 && s.qdepth==1 && s.flags==combined && s.final,"contract");
    x->mode=s.mode; x->scout=s.scout; x->final=true;
    x->previous=s.previous; x->currentChild=s.currentChild;
    x->stats=s.stats; x->extra=s.extra;
    copy_n(s.path,2,x->path);
    copy_n(s.table,2048,x->table);
    for(int i=0;i<2;i++)copy_n(s.hist[i],4096,x->hist[i]);
    for(int i=0;i<maxply;i++)copy_n(s.killers[i],2,x->killers[i]);
    return x;
}
struct Delta{int tt=0,kill=0,hist=0;};
Delta changes(const Search& a,const Search& b){
    Delta x;
    for(int i=0;i<2048;i++)x.tt+=a.table[i].key!=b.table[i].key||a.table[i].move!=b.table[i].move;
    for(int i=0;i<maxply;i++)for(int j=0;j<2;j++)x.kill+=a.killers[i][j]!=b.killers[i][j];
    for(int c=0;c<2;c++)for(int i=0;i<4096;i++)x.hist+=a.hist[c][i]!=b.hist[c][i];
    return x;
}
struct Trace:NoEvents{
    // 0 unchanged, 1 exact-key promotion, 2 prefer check, 3 min degree.
    int policy=0,target=-1,current=-1,root=-1,lo=0,hi=0,first=-1,actualCut=-1,played=0,tests=0;
    int principal=-1,hint=-1,callCount=0;
    bool closed=false;
    U prefix=0,firstN=0,local=0;
    vector<Ranked> ordered;
    Search* owner=nullptr;
    unique_ptr<Search> entry,exitState;
    void before(const Board&,int p,int,int,int,int,int i,Move,U){
        if(!p)current=i;
    }
    void inspect(Search& s,const Board& b,int p,int,int a,int z,Ranked* list,int n,int pv,int ttKey,U start){
        if(p!=1||current!=1||closed||n<2)return;
        need(!entry && start+1==s.stats.nodes,"unique target");
        lo=a;hi=z;prefix=start;owner=&s;entry=copyEntry(s);
        root=s.currentChild;principal=pv;hint=ttKey;
        need(s.previous.length==0||s.previous.moves[0]!=root,"rank two cannot follow PV");
        need(pv<0&&a==(s.scout?z-1:-infinity),"unexpected window");
        ordered.assign(list,list+n);
        int at=0;
        if(policy==1){
            while(at<n&&key(list[at].m)!=target)at++;
            need(at<n,"target missing");
        }else if(policy){
            int width=257;
            for(int j=0;j<min(n,4);j++){
                auto child=core::play(b,list[j].m);tests++;
                if(policy==2){
                    if(core::in_check(child)){at=j;break;}
                }else{
                    Move replies[256];int degree=core::generate(child,replies);
                    if(degree<width){at=j;width=degree;}
                }
            }
        }
        rotate(list,list+at,list+at+1);
    }
    void after(int p,int k,int i,int v,U began,U ended,int){
        if(p==1&&entry&&!closed){
            if(!i){first=k;firstN=ended-began;}
            if(v>=hi)actualCut=k;
        }
    }
    void finish(int p,int,int,int,int,int n,U start,U end){
        if(p==1&&current==1){
            callCount++;
            if(!closed&&entry){
                need(start==prefix&&n>0,"scope");
                played=n;local=end-start-1;exitState=copyEntry(*owner);
            }
            closed=true;
        }
    }
};
struct Root {e8::Result v;long long ns;};
Root runSite(const Inputs& in,Trace& ev){
    auto clock=clock_ns();
    auto v=run(in.game,in.d,15,0,in.pvs,ev);
    auto ns=clock_ns()-clock;
    verify(in.game,v);
    return {v,ns};
}
// Independent fail-hard AB. No ranking state, hints or windows inherited
// from the discovery engine. Same native legal and ray kernels.
struct Verifier{
    vector<Board> past;
    U n=0;
    int test(int depth,int q,int ply,int a,int b){
        ++n;
        Board x=past.back();
        bool check=core::in_check(x);
        if(!core::has_legal(x))return check?ply-30000:0;
        if(core::rules::insufficient(x)||x.half>=100)return 0;
        int seen=0;
        for(int j=(int)past.size()-1;j>=0&&j>=(int)past.size()-1-x.half;j-=2)
            if(core::rules::same_position(x,past[j])&&++seen==3)return 0;
        if(depth==0&&q==0)return ray_score(x);
        if(!depth&&!check){
            a=max(a,ray_score(x));
            if(a>=b)return b;
        }
        Move mm[256];int z=core::generate(x,mm,!depth);
        stable_sort(mm,mm+z,[](Move m,Move v){return rank_of(m)<rank_of(v);});
        for(int i=0;i<z;i++){
            past.push_back(core::play(x,mm[i]));
            int value=-test(depth?depth-1:0,depth?q:q-1,ply+1,-b,-a);
            past.pop_back();
            if(value>=b)return b;
            a=max(a,value);
        }
        return a;
    }
};
struct Probe {int score;U n;};
Probe price(const Search& s,Move m,int d,int a,int b){
    auto x=copyEntry(s);
    auto& f=x->path[1];
    auto child=core::play(f.b,m);
    x->path[2]={child,core::rules::update_key(f.hash,f.b,m,child)};
    NoEvents noop;Line sequence;
    int score=-x->visit(2,d-2,1,-b,-a,false,sequence,noop);
    return {score,x->stats.nodes-s.stats.nodes};
}
struct Item {int id,exact; U n;};
void investigate(const Inputs& in,ostream& out){
    Trace orig;
    const auto& g=in.game;
    auto ref=runSite(in,orig);
    int value=ref.v.a.value;
    auto output=[&](string policy,const Trace& t,const Root& r){
        need(r.v.a.value==value,"decision");
        Delta delta{};
        if(orig.entry){
            need(t.entry&&t.exitState&&t.prefix==orig.prefix&&t.lo==orig.lo&&t.hi==orig.hi&&t.root==orig.root,"matched site");
            need(t.ordered.size()==orig.ordered.size(),"list length");
            for(size_t i=0;i<t.ordered.size();i++)
                need(key(t.ordered[i].m)==key(orig.ordered[i].m)&&t.ordered[i].score==orig.ordered[i].score,"matched original order");
            auto ds=changes(*orig.entry,*t.entry);
            need(!(ds.tt||ds.hist||ds.kill),"matched information");
            delta=changes(*orig.exitState,*t.exitState);
        }
        out<<"S,"<<in.id()<<','<<policy<<','<<value<<','<<head(r.v.a)<<','<<r.v.t.nodes<<','<<r.v.t.evals<<','<<r.v.e.research
           <<','<<t.root<<','<<t.prefix<<','<<t.lo<<','<<t.hi<<','<<t.ordered.size()<<','<<t.hint<<','<<t.first<<','<<t.firstN
           <<','<<t.actualCut<<','<<t.played<<','<<t.local<<','<<t.callCount<<','<<delta.tt<<','<<delta.kill<<','<<delta.hist
           <<','<<t.tests<<','<<r.ns<<"\n";
    };
    output("base",orig,ref);
    if(!orig.entry)return;
    const Search& s=*orig.entry;
    auto b=s.path[1].b;
    vector<Item> valid;
    Verifier check;
    for(auto& z:g.path)check.past.push_back(z.b);
    check.past.push_back(b);
    int order=0;
    for(auto r:orig.ordered){
        Move m=r.m;int k=key(m);
        auto v=price(s,m,in.d,-infinity,infinity);
        auto null=price(s,m,in.d,orig.hi-1,orig.hi);
        auto wide=price(s,m,in.d,-infinity,orig.hi);
        auto actual=in.pvs?null:wide;
        if(!order)need(orig.first==k&&orig.firstN==actual.n,"default price");
        auto child=core::play(b,m);
        check.past.push_back(child);
        U before=check.n;
        int witness=-check.test(in.d-2,1,2,-v.score-1,-v.score+1);
        check.past.pop_back();
        need(witness==v.score,"independent challenge");
        for(auto p:{null,wide}){
            need((p.score>=orig.hi)==(v.score>=orig.hi),"entailment");
            if(p.score>=orig.hi)need(p.score<=v.score,"lower bound");
            else need(p.score>=v.score,"upper bound");
        }
        if(wide.score<orig.hi)need(wide.score==v.score,"wide interior");
        if(v.score>=orig.hi)valid.push_back({k,v.score,actual.n});
        Move replies[256];
        out<<"C,"<<in.id()<<','<<++order<<','<<k<<','<<r.score<<','<<int(m.piece)<<','<<int(m.victim)<<','<<int(m.promo)
           <<','<<core::in_check(child)<<','<<core::generate(child,replies)<<','<<s.hist[b.side][k/8]
           <<','<<v.score<<','<<v.n<<','<<null.score<<','<<null.n<<','<<wide.score<<','<<wide.n<<','<<(check.n-before)<<"\n";
    }
    need(valid.empty()==(orig.actualCut<0),"baseline cutoff vs truth");
    if(!valid.empty()){
        need(valid.front().id==orig.actualCut,"earliest witness");
        auto less=[](Item a,Item b){return tie(a.n,a.id)<tie(b.n,b.id);};
        auto cheap=*min_element(valid.begin(),valid.end(),less);
        auto strong=*min_element(valid.begin(),valid.end(),[&](Item a,Item b){return a.exact==b.exact?less(a,b):a.exact>b.exact;});
        for(auto [name,item]:{pair{"first",valid.front()},pair{"strong",strong},pair{"cheap",cheap}}){
            Trace z;z.policy=1;z.target=item.id;
            auto test=runSite(in,z);
            need(z.first==item.id&&z.actualCut==z.first&&z.firstN==item.n&&z.local==item.n,"forced reply proof");
            output(name,z,test);
        }
    }
    for(int i:{2,3}){
        Trace t;t.policy=i;
        auto test=runSite(in,t);
        output(i==2?"check":"degree",t,test);
    }
}
}
int main(int argc,char** argv)try{
    need(argc==6,"D PVS start stop output");
    initialize();
    auto games=e8::read("train");
    int d=stoi(argv[1]),p=stoi(argv[2]);
    ofstream rows(argv[5]);need(bool(rows),"output");
    for(int j=stoi(argv[3]);j<stoi(argv[4]);j++){
        investigate({d,p,games.at(j)},rows);
        rows.flush();need(bool(rows),"flush");
    }
}catch(exception& e){cerr<<e.what()<<endl;return 1;}
