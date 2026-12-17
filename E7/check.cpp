#include <array>
#include <type_traits>
#include <set>
#include <sstream>
#include <iostream>
#include <fstream>
#include <memory>
#ifndef SUBJECT
#define SUBJECT "../engine/search.h"
#endif
#include SUBJECT
using namespace janus;
using namespace janus::full;
using namespace core::rules;
using std::string;
using std::vector;
static_assert(!std::is_constructible_v<Search,Path&&>);
int record;
void insist(bool yes,const char* why){if(!yes)throw std::runtime_error(why);}
struct Gold {Path path; int d,q,e,score; std::set<int> best;};
Gold parse_reference(string row){
    std::istringstream fields(row);
    string text;
    auto field=[&](){std::getline(fields,text,'|');return text;};
    auto root=core::parse(field());
    Gold g{start(root),0,0,0,0,{}};
    History independent(root);
    std::istringstream moves(field());
    for(string token;moves>>token;){
        Move m=parse_move(g.path.back().b,token);
        append(g.path,m);
        independent.push(token);
        auto& frame=g.path.back();
        insist(independent.current()==frame.b && frame.hash==position_key(frame.b) && frame.hash==independent.key(),"historical frame");
    }
    g.d=stoi(field());g.q=stoi(field());g.e=stoi(field());g.score=stoi(field());
    string tail;
    std::getline(fields,tail);
    std::istringstream best(tail);
    for(int n;best>>n;)g.best.insert(n);
    return g;
}
void restored(const Path& a,const Path& b){
    insist(a.size()==b.size(),"history size");
    for(size_t i=0;i<a.size();i++)insist(a[i].b==b[i].b && a[i].hash==b[i].hash,"played history mutation");
}
bool drawn(const Path& p){
    auto& b=p.back().b;
    if(b.half>=100 || insufficient(b))return true;
    int n=0;
    for(auto& r:p)if(same_position(r.b,b))++n;
    return n>=3;
}
// Independent geometry and piece-square arithmetic, no attack lookup.
int manual(const Board& b,int mode){
    int sum=0;
    for(int c=0;c<2;c++)for(int p=0;p<6;p++){
        U src=b.bb[c][p];
        while(src){
            int s=std::countr_zero(src);src&=src-1;
            int pts=std::array<int,6>{100,320,330,500,900,0}[p];
            int x=s%8,y=s/8;
            if(mode && !p)pts+=8*(c?7-y:y);
            if(mode && (p==1||p==2))pts+=4*(7-(std::abs(x*2-7)+std::abs(y*2-7))/2);
            if(p==2 || p==3 || p==4){
                for(int dx=-1;dx<=1;dx++)for(int dy=-1;dy<=1;dy++){
                    if((!dx&&!dy)||(p==2 && !(dx*dy))||(p==3 && dx*dy))continue;
                    for(int u=x+dx,v=y+dy;unsigned(u)<8 && unsigned(v)<8;u+=dx,v+=dy){
                        pts++;
                        if(core::occ(b)&(U(1)<<(u+8*v)))break;
                    }
                }
            }
            sum+=c==b.side?pts:-pts;
        }
    }
    return sum;
}
U expanded=0;
int exhaustive(Path& path,int d,int q,int e,int ply,std::set<int>* top=nullptr){
    expanded++;
    Board b=path.back().b;
    Move moves[256];int n=core::generate(b,moves);
    bool check=core::in_check(b);
    if(!n)return check?ply-30000:0;
    if(drawn(path))return 0;
    if(!d && !q)return manual(b,e);
    int best=d||check?-32000:manual(b,e);
    for(int i=0;i<n;i++){
        Move m=moves[i];
        if(!d && !check && !m.capture && !m.promo)continue;
        Board child=core::play(b,m);
        path.push_back({child,position_key(child)});
        int v=-exhaustive(path,d?d-1:0,d?q:q-1,e,ply+1);
        path.pop_back();
        if(top && v>=best){
            if(v>best)top->clear();
            top->insert(key(m));
        }
        if(v>best)best=v;
    }
    return best;
}
U evaluated=0,lines=0,cutoffs=0,checks=0,interrupts=0,edges=0,ordered=0,bounds=0,poisons=0,mixed=0;
bool same_line(const Line& a,const Line& b){
    return a.length==b.length && std::equal(a.moves,a.moves+a.length,b.moves);
}
void verify_answer(const Answer& a,const Gold& g,int lo,int hi){
    checks++;
    int v=a.value;
    insist(g.score<=lo?(g.score<=v && v<=lo):g.score>=hi?(g.score>=v && v>=hi):v==g.score,"wrong score or bound");
    bool exact=lo<g.score && g.score<hi;
    if(!exact)bounds++;
    insist(a.line.length>=0 && a.line.length<=g.d+g.q,"PV length");
    insist((a.line.length==0)==g.best.empty(),"missing or spurious root move");
    if(exact && a.line.length)insist(g.best.count(a.line.moves[0]),"suboptimal root move");
    Path path=g.path;
    for(int i=0;i<a.line.length;i++){
        const Board& b=path.back().b;
        insist(!drawn(path),"PV continues after draw");
        int k=a.line.moves[i];
        Move m=legal_move(b,k/512,(k/8)%64,k%8);
        insist(i<g.d || core::in_check(b) || m.capture || m.promo,"PV includes quiet tactical move");
        append(path,m);
        insist(path.back().hash==position_key(path.back().b),"PV child hash");
        lines++;
    }
    auto& b=path.back().b;int leaf;
    if(!core::has_legal(b))leaf=core::in_check(b)?a.line.length-30000:0;
    else if(drawn(path))leaf=0;
    else{
        insist(a.line.length>=g.d,"early PV end");
        if(a.line.length<g.d+g.q)insist(!core::in_check(b),"stand pat in check");
        leaf=manual(b,g.e);
        evaluated++;
    }
    insist((a.line.length%2?-leaf:leaf)==v,"PV leaf or geometric evaluation");
}
struct Interrupted{};
struct Audit {
    Search& s;
    Frame parents[maxply]{};
    int stop=0;
    U digest=0,finishes=0;
    vector<std::pair<int,int>> root;
    explicit Audit(Search& live):s(live){}
    void tick(int event,U id){
        digest=(digest*1099511628211ULL)^id^U(event);
        if(stop && !--stop)throw Interrupted{};
    }
    void before(const Board& b,int ply,int d,int a,int beta,int n,int i,Move m,U id){
        insist(a<beta && i<n && ply<maxply,"window, ply or rank");
        parents[ply]=s.path[ply];
        auto& child=s.path[ply+1];
        insist(parents[ply].b==b && parents[ply].hash==position_key(b),"parent frame");
        insist(child.b==core::play(b,m) && child.hash==position_key(child.b),"descendant frame");
        if(!d && !core::in_check(b))insist(m.capture || m.promo,"wrong tactical edge");
        tick(1,id^U(key(m)));
    }
    void after(int ply,int k,int i,int value,U begin,U end,int reply){
        auto& parent=parents[ply];
        insist(parent.b==s.path[ply].b && parent.hash==s.path[ply].hash && end>begin,"child return restoration");
        if(ply==0)root.emplace_back(k,value);
        tick(2,end^U(k)^U(i)^U(value)^U(reply));
    }
    void finish(int ply,int d,int q,int lo,int hi,int n,U start,U end){
        insist(start<end && lo<hi && n>=0 && d>=0 && q>=0 && ply<=maxply,"node exit");
        finishes++;
        tick(3,end^U(lo)^U(hi)^U(start));
    }
};
std::array<U,15> counters(Stats a){return {a.nodes,a.qnodes,a.evals,a.generated,a.edges,a.cuts,a.first,a.hits,a.probes,a.exchanges,a.scored,a.stand,a.exact,a.low,a.high};}
struct Replay{Answer result;Stats stats;U digest;};
Replay audit(const Gold& g,int flags,int lo,int hi,int setup=0,int stop=0){
    Path past=g.path;
    auto worker=std::make_unique<Search>(past,flags,g.q,g.e);
    Search& s=*worker;
    if(setup==1)for(int d=1;d<g.d;d++)s.search(d);
    if(setup==2 || setup==3){
        auto h=past.back().hash;
        int hint=32767; // cannot be a legal move
        if(setup==3){
            Move m[256];int n=core::generate(past.back().b,m);
            if(n)hint=key(m[n-1]);
        }
        s.table[h%2048]={h,hint};
        poisons++;
    }
    if(setup==4 && g.d>=3 && !g.best.empty()){
        s.final=true;s.probeKey=*g.best.begin();mixed++;
    }
    if(setup==5 && g.d>=2 && !g.best.empty()){
        Move m[256];int n=core::generate(past.back().b,m);
        if(n){
            Board z=core::play(past.back().b,m[0]);
            s.forceChild=key(m[0]);int k=core::generate(z,m);
            if(k){s.final=true;s.forcedReply=key(m[k-1]);mixed++;}
        }
    }
    Stats before=s.stats;
    Audit observer(s);observer.stop=stop;
    Answer v;
    try{v=s.iteration(g.d,lo,hi,observer);}
    catch(const Interrupted&){
        insist(stop>0,"unexpected interrupt");
        restored(g.path,past);
        insist(s.path[0].b==past.back().b && s.path[0].hash==past.back().hash,"interrupted root");
        interrupts++;
        throw;
    }
    insist(!stop,"missed interrupt");
    restored(g.path,past);
    insist(s.path[0].b==past.back().b && s.path[0].hash==past.back().hash,"root change");
    insist(observer.finishes==s.stats.nodes-before.nodes,"exit accounting");
    insist(s.stats.high+s.stats.low+s.stats.exact==s.stats.nodes,"bound accounting");
    if(setup!=4)insist(s.stats.nodes-before.nodes==s.stats.edges-before.edges+1,"tree accounting");
    edges+=s.stats.edges-before.edges;cutoffs+=s.stats.cuts-before.cuts;
    verify_answer(v,g,lo,hi);
    if(!observer.root.empty()){
        auto chosen=std::max_element(observer.root.begin(),observer.root.end(),[](auto& a,auto& b){return a.second<b.second;});
        insist(v.line.length && chosen->first==v.line.moves[0] && chosen->second==v.value,"unstable tie or root return");
        ordered++;
    }
    return {v,s.stats,observer.digest};
}
void controls(){
    // Collision probes intentionally alter historical hashes but preserve boards.
    auto root=core::parse("4k1n1/8/8/8/8/8/8/R3K1N1 w - - 8 5");
    Path fake=start(root);
    auto other=core::parse("4k1n1/8/8/8/8/8/8/1R2K1N1 w - - 8 5");
    fake.insert(fake.begin(),8,Frame{other,fake.back().hash});
    auto s=std::make_unique<Search>(fake);
    insist(!s->draw(0),"false repetition on forced key collision");
    for(int i:{0,4})fake[i].b=root;
    insist(s->draw(0),"same board repetition missing");
    auto fresh=start(root);
    auto reject=[](auto fn){
        try{fn();}catch(const std::invalid_argument&){return;}
        throw std::runtime_error("missing input rejection");
    };
    Path empty;
    reject([&]{auto dead=std::make_unique<Search>(empty);});
    reject([&]{auto dead=std::make_unique<Search>(fresh,0,5,0);});
    reject([&]{auto dead=std::make_unique<Search>(fresh,0,-1,0);});
    reject([&]{auto dead=std::make_unique<Search>(fresh,0,1,2);});
    auto original=std::make_unique<Search>(fresh);
    reject([&]{original->search(0);});
    reject([&]{original->search(8);});
    reject([&]{original->search(1,5,5);});
    reject([&]{original->search(1,-32001,0);});
    reject([&]{original->search(1,0,32001);});
    insist(!original->stats.nodes,"invalid call visited nodes");
    auto a=original->search(1);
    auto b=s->search(1);
    insist(a.value!=0 && b.value==0 && fresh.back().hash==fake.back().hash,"history-dependent TT counterexample");
    // Confirm that ordinary game history differences can yield different
    // scores at identical six-field root states. No forged hashes are used.
    auto real=start(core::parse("4k1n1/8/8/8/8/8/8/R3K1N1 w - - 0 1"));
    for(int lap=0;lap<2;lap++)for(auto u:{"g1f3","g8f6","f3g1","f6g8"})
        append(real,parse_move(real.back().b,u));
    auto replayed=std::make_unique<Search>(real);
    insist(real.back().b==fresh.back().b && real.back().hash==fresh.back().hash,"same state");
    insist(replayed->search(1).value==0 && a.value==514,"real history-dependent score");
    auto clocked=root;clocked.half=100;
    auto expired=start(clocked);
    auto ended=std::make_unique<Search>(expired);
    insist(ended->search(1).value==0 && expired.back().hash==fresh.back().hash,"clock-sensitive TT counterexample");
    std::cout<<"Same board hash and placement. Fresh value "<<a.value<<", repeated and clocked value 0\n";
}
void exercise(Gold g){
    std::set<int> found;
    Path copy=g.path;
    int truth=exhaustive(copy,g.d,g.q,g.e,0,&found);
    restored(g.path,copy);
    insist(truth==g.score && found==g.best,"exhaustive minimax vs external oracle");
    for(int f:{0,cap,cap|see,pv,tt,killer,history,cap|pv,cap|tt,cap|killer,cap|history,combined,combined|see}){
        auto r=audit(g,f,-32000,32000);
        auto s=std::make_unique<Search>(g.path,f,g.q,g.e);
        Answer plain=s->search(g.d);
        insist(plain.value==r.result.value && same_line(plain.line,r.result.line) && counters(s->stats)==counters(r.stats),"release/instrumented disagreement");
    }
    for(int z=2;z<=5;z++)audit(g,combined|see,-32000,32000,z);
    std::array<std::pair<int,int>,5> windows{{{-1,0},{g.score-1,g.score},{g.score,g.score+1},{g.score-3,g.score+3},{g.score+7,g.score+8}}};
    for(auto [lo,hi]:windows)audit(g,combined,lo,hi,1);
    auto first=audit(g,combined,-32000,32000,1);
    auto s=std::make_unique<Search>(g.path,combined,g.q,g.e);
    for(int d=1;d<g.d;d++)s->search(d);
    U events=3*(first.stats.nodes-s->stats.nodes)-2;
    std::set<int> stops{1,int((events+1)/2),int(events)};
    for(int stop:stops){
        try{audit(g,combined,-32000,32000,1,stop);insist(false,"not stopped");}
        catch(const Interrupted&){}
        auto replay=audit(g,combined,-32000,32000,1);
        insist(replay.result.value==first.result.value && replay.digest==first.digest &&
               same_line(replay.result.line,first.result.line) && counters(replay.stats)==counters(first.stats),"replay discrepancy");
    }
}
int main()try{
    initialize();
    controls();
    std::ifstream input("data/reference.txt");
    string line;
    int depth[8]{},terminal=0,ties=0;
    while(std::getline(input,line)){
        record++;
        auto g=parse_reference(line);
        depth[g.d]++;terminal+=g.best.empty();ties+=g.best.size()>1;
        exercise(g);
    }
    insist(record==66,"unexpected oracle size");
    std::cout<<"PASS reference "<<record<<" depth1 "<<depth[1]<<" depth2 "<<depth[2]<<" depth3 "<<depth[3]<<" terminal "<<terminal<<" ties "<<ties<<" exhaustive nodes "<<expanded<<"\n";
    std::cout<<"PASS checked answers "<<checks<<" bounds "<<bounds<<" root order "<<ordered<<" PV edges "<<lines<<" PV evaluations "<<evaluated<<"\n";
    std::cout<<"PASS audited edges "<<edges<<" cutoffs "<<cutoffs<<" interrupt/replay "<<interrupts<<" TT probes "<<poisons<<" forced intervention runs "<<mixed<<"\n";
    return 0;
}catch(const std::exception& e){
    std::cout<<"REJECT record "<<record<<" "<<e.what()<<'\n';
    return 1;
}

