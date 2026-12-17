// Measure the same dynamic requests under several policies. Not linked into a player.
#include "net.h"
#include <random>
#include <numeric>
#include <sstream>
#include <memory>
#include <iomanip>
#include <chrono>
namespace logging20 {
using core::Move;
struct Event{
    Move move;
    int ply,expected;
    bool write;
    unsigned char fraction;
};
inline std::vector<Event> tape;
inline uint64_t rng;
inline void edge(int p,Move m){tape.push_back({m,p+1,0,true,0});}
inline int leaf(int p,int score){
    rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;
    tape.push_back({{},p,score,false,(unsigned char)(rng>>61)});
    return score;
}
}
#include "play.h"
#include "linear.h"
using namespace std;
using namespace janus::play;
using namespace logging20;
using core::U;using neuro::require;using core::Board;
using State=Network::State;
using Joint=conventional::Linear<1,true>;
const string initial="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
void janus::play::publish(const string&){throw logic_error("unexpected publication");}
template<class T> inline void consume(const T& x){asm volatile(""::"m"(x):"memory");}
template<class Work> long long timed(int n,Work fn){
    auto start=Clock::now();for(int i=0;i<n;i++)fn(i);
    return chrono::duration_cast<chrono::nanoseconds>(Clock::now()-start).count();
}
struct Watch{
    int descents=0,direct=0,returns=0,ascents=0,delayed=0;
    int edits=0,queries=0;
    long long sum=0;
};
struct Example{
    Board a,b;
    State s,t;
    Move m;
};
static vector<Example> samples;
static constexpr int bare=0,edits=1,eager=2,rebuild=3,deferred=4,nohead=5;
template<int plan,bool audit=false> __attribute__((noinline)) Watch play(const Board& root,int threshold){
    Board b[horizon+1];State s[horizon+1];Move edge[horizon];
    int valid=0;
    b[0]=root;bool direct[horizon+1]{};int prev=0;Watch w;
    if constexpr(plan==edits||plan==eager||plan==deferred){
        weights.refresh(root,s[0]);consume(s[0]);
    }
    for(const auto& e:tape){
        int p=e.ply;
        if(e.write){
            if constexpr(audit){
                require(p>=1&&p<=prev+1&&p<=8,"ply");
                w.returns+=prev>=p;w.ascents+=prev-p+1;prev=p;
                direct[p]=false;w.descents++;
            }
            const auto& a=b[p-1];b[p]=core::play(a,e.move);consume(b[p]);
            if constexpr(plan==edits||plan==eager){
                weights.step(a,b[p],e.move,s[p-1],s[p]);
                consume(s[p]);
                if constexpr(audit){
                    State exact;
                    weights.refresh(b[p],exact);
                    require(exact.a[0]==s[p].a[0]&&exact.a[1]==s[p].a[1]&&exact.material==s[p].material,"edit mismatch");
                    if(samples.size()<64)samples.push_back({a,b[p],s[p-1],s[p],e.move});
                    w.edits++;
                }
            }
            if constexpr(plan==deferred){edge[p-1]=e.move;valid=min(valid,p-1);}
            continue;
        }
        if constexpr(audit){
            require(p>=0&&p<=prev,"query ply");
            w.ascents+=prev-p;w.returns+=prev>p;prev=p;
        }
        if(e.fraction>=threshold)continue;
        if constexpr(plan==rebuild||plan==nohead){weights.refresh(b[p],s[p]);consume(s[p]);}
        if constexpr(plan==deferred)while(valid<p){
            int j=valid++;
            weights.step(b[j],b[j+1],edge[j],s[j],s[j+1]);consume(s[j+1]);
            if constexpr(audit)w.edits++;
        }
        int answer=e.expected;
        if constexpr(plan==eager||plan==rebuild||plan==deferred)answer=weights.score(s[p],b[p].side);
        w.sum+=answer;
        if constexpr(audit){
            require(answer==e.expected,"trace cp");
            if(!direct[p]){direct[p]=true;w.direct++;}
            w.queries++;
        }
    }
    return w;
}
using Run=Watch(*)(const Board&,int);
const Run execs[]={play<bare>,play<edits>,play<eager>,play<rebuild>,play<deferred>,play<nohead>};
const Run checks[]={play<bare,true>,play<edits,true>,play<eager,true>,play<rebuild,true>,play<deferred,true>,play<nohead,true>};
struct Ids{int n;short index[2][32];};
inline Ids extract(const Board& b){
    Ids r;r.n=0;
    for(int c=0;c<2;c++)for(int j=0;j<6;j++)for(auto z=b.bb[c][j];z;z&=z-1){
        int k=countr_zero(z);
        for(int p=0;p<2;p++)r.index[p][r.n]=Network::index(p,j,c,k);
        r.n++;
    }
    return r;
}
inline void given(const Ids& ids,State& s){
    for(int p:{0,1}){
        s.a[p]=weights.bias;
        for(int i=0;i<ids.n;i++){
            auto& r=weights.x[ids.index[p][i]];
            for(int k=0;k<64;k++)s.a[p][k]+=r[k];
        }
    }
}
void kernels(mt19937& gen){
    require(!samples.empty(),"empty trace");
    vector<Ids> rows;
    for(auto& u:samples){
        auto ids=extract(u.b);
        rows.push_back(ids);
        State r;given(ids,r);
        require(r.a[0]==u.t.a[0]&&r.a[1]==u.t.a[1],"known inputs");
    }
    constexpr int n=24576;
    vector<int> order(9);iota(order.begin(),order.end(),0);shuffle(order.begin(),order.end(),gen);
    cout<<",\"ring\":"<<samples.size()<<",\"kernelCalls\":"<<n<<",\"kernels\":[";
    bool sep=false;
    for(int k=0;k<2;k++,reverse(order.begin(),order.end()))for(int j:order){
        if(sep)cout<<",";sep=true;
        State s;
        int size=int(samples.size());auto p=samples.data();auto f=rows.data();
        auto time=timed(n,[&](int i){
            int h=i%size;auto& x=p[h];
            switch(j){
                case 0: consume(x.b);break;
                case 1:{auto arr=extract(x.b);consume(arr);break;}
                case 2: given(f[h],s);consume(s.a);break;
                case 3: weights.refresh(x.b,s);consume(s);break;
                case 4: weights.step(x.a,x.b,x.m,x.s,s);consume(s);break;
                case 5:{int ans=weights.score(x.t,x.b.side);consume(ans);break;}
                case 6:{auto next=core::play(x.a,x.m);consume(next);break;}
                // Returning selects the unchanged ancestor by address. Copy is a counterfactual.
                case 7: consume(x.s);break;
                case 8: s=x.s;consume(s);break;
            }
        });
        cout<<"["<<j<<","<<time<<"]";
    }
    cout<<"]";
}
void experiment(Job& j,int seed){
    tape.clear();rng=seed+1;samples.clear();
    mt19937 gen(seed);
    Counters q{};Line line;Trace t;U n=0;
    auto worker=make_unique<Worker<true>>(j);
    int score=worker->one(-1,line,n,t,q);
    auto& b=j.past.back().b;
    auto full=checks[eager](b,8);
    require(q.changes==U(full.descents)&&t.evals==U(full.queries),"event counts");
    cout<<"{\"score\":"<<score<<",\"n\":"<<n<<",\"evals\":"<<t.evals<<",\"changes\":"<<full.descents
        <<",\"direct\":"<<full.direct<<",\"ascents\":"<<full.ascents<<",\"returns\":"<<full.returns
        <<",\"checksum\":"<<full.sum<<",\"pv\":[";
    for(int r=0;r<line.length;r++)cout<<(r?",\"":"\"")<<uci(line.moves[r])<<"\"";
    cout<<"]";
    kernels(gen);
    const int loops=max(1,int(24576/tape.size()));
    vector<pair<int,int>> order;
    cout<<",\"passes\":"<<loops<<",\"thinned\":[";
    for(int f:{0,1,2,3,4,6,8}){
        auto c=checks[deferred](b,f);
        if(f==8)require(c.sum==full.sum,"deferral mismatch");
        if(f)cout<<",";
        cout<<"["<<f<<","<<c.queries<<","<<c.edits<<","<<c.sum<<"]";
        for(int j:{eager,rebuild,deferred,bare,edits,nohead}){
            if(j==nohead&&f!=8)continue;
            order.emplace_back(f,j);
            auto w=execs[j](b,f);
            require(w.sum==c.sum,"policy mismatch");
        }
    }
    shuffle(order.begin(),order.end(),gen);bool sep=false;
    cout<<"],\"raw\":[";
    for(int a=0;a<2;a++,reverse(order.begin(),order.end()))for(auto [f,j]:order){
        if(sep)cout<<",";sep=true;
        auto task=execs[j];long long sum=0;
        auto ns=timed(loops,[&](int){sum+=task(b,f).sum;});
        consume(sum);
        cout<<"["<<f<<","<<j<<","<<ns<<","<<sum<<"]";
    }
    cout<<"]}"<<endl;
}
int main(int argc,char**argv){
    if(argc!=5)return 2;
    constexpr int m=17;
    Joint linear;
    long long neural[m],joint[m];
    for(int r=0;r<m;r++){
        neural[r]=timed(1,[&](int){weights.load(argv[1],argv[2]);consume(weights);});
        joint[r]=timed(1,[&](int){linear.load(argv[3],argv[4]);consume(linear);});
    }
    cout<<"{\"bytes\":["<<sizeof(weights)<<","<<sizeof(State)<<","<<alignof(State)<<","<<sizeof(Evaluator)
        <<","<<sizeof(Worker<false>)<<","<<sizeof(Slot)<<","<<sizeof(Joint)<<","<<sizeof(conventional::memo)
        <<","<<sizeof(core::Move)<<","<<sizeof(core::Board)<<"],\"load\":[";
    for(int i=0;i<m;i++)cout<<(i?",[":"[")<<neural[i]<<","<<joint[i]<<"]";
    cout<<"]}"<<endl;
    janus::initialize();
    string s;
    while(getline(cin,s)){
        Job j;istringstream in(s);int seed;
        if(!(in>>seed))return 3;
        j.depth=4;j.config.q=4;
        j.past=janus::full::start(core::parse(initial));
        string option;
        while(in>>option)janus::full::append(j.past,core::rules::parse_move(j.past.back().b,option));
        experiment(j,seed);
    }
}
