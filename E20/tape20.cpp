// Counterfactual timing diagnostic, never a deployed player.
#include "play.h"
#include <sstream>
#include <random>
#include <algorithm>
#include <vector>
#include <stdexcept>
namespace J=janus::play;
namespace T=J::tape;
using core::U;
using neuro::require;
using namespace std;
void J::publish(const string&){throw logic_error("no publication");}
struct Reading{
    int cp=0;
    J::Line line;
    U n=0;
    long long dt=0;
};
template<int P,int Mode> __attribute__((noinline)) Reading job(J::Job& j){
    using S=J::Worker<false,T::Lens<P,Mode>>;
    T::wrong=T::dist=0;T::index=0;
    require(T::cost_mask==0,"invalid control word");
    auto begin=J::Clock::now();
    if constexpr(P==T::H)fill_n(J::learned::table14,128,J::learned::Record14{});
    if constexpr(P==T::A)fill_n(conventional::memo,128,conventional::Memo{});
    J::Trace tr;J::Counters count{};
    Reading ret;
    {
        auto worker=make_unique<S>(j);
        ret.cp=worker->one(-1,ret.line,ret.n,tr,count);
    }
    ret.dt=chrono::duration_cast<chrono::nanoseconds>(J::Clock::now()-begin).count();
    if constexpr(Mode==T::meter||Mode==T::check)require(T::index==T::value.size(),"unread answer");
    return ret;
}
using Run=Reading(*)(J::Job&);
Run nominal[3]={job<T::H,T::plain>,job<T::N,T::plain>,job<T::A,T::plain>};
Run capture[3]={job<T::H,T::save>,job<T::N,T::save>,job<T::A,T::save>};
Run audit[4]={job<T::H,T::check>,job<T::N,T::check>,job<T::A,T::check>,job<T::Bare,T::check>};
Run charge[5]={job<T::H,T::meter>,job<T::N,T::meter>,job<T::A,T::meter>,job<T::Bare,T::meter>,job<T::N,T::meter>};
void compare(const Reading& x,const Reading& y){
    require(x.cp==y.cp&&x.n==y.n&&x.line.length==y.line.length,"root");
    for(int i=0;i<x.line.length;i++)require(x.line.moves[i]==y.line.moves[i],"pv");
}
void cell(J::Job& j,int k,mt19937& gen){
    T::value.clear();T::marks.clear();T::origin=k;
    auto ref=capture[k](j);
    compare(ref,nominal[k](j));
    cout<<"{\"key\":"<<k<<",\"n\":"<<ref.n<<",\"evals\":"<<T::value.size()<<",\"score\":"<<ref.cp<<",\"pv\":[";
    for(int i=0;i<ref.line.length;i++)cout<<(i?",\"":"\"")<<J::uci(ref.line.moves[i])<<"\"";
    cout<<"],\"scores\":[";
    for(int r=0;r<4;r++){
        compare(ref,audit[r](j));
        cout<<(r?",[":"[")<<T::wrong<<","<<T::dist<<"]";
        compare(ref,charge[r](j));
    }
    vector<int> order={0,1,2,3,4,5};shuffle(order.begin(),order.end(),gen);
    bool comma=false;
    cout<<"],\"prices\":[";
    for(int pass=0;pass<2;pass++,reverse(order.begin(),order.end())){
        for(int r:order){
            auto reading=(r==5?nominal[k]:charge[r])(j);
            compare(ref,reading);
            cout<<(comma?",[":"[")<<r<<","<<reading.dt<<"]";
            comma=true;
        }
    }
    cout<<"]}";
}
int main(int argc,char** argv){
    if(argc!=5)return 3;
    janus::initialize();
    J::weights.load(argv[1],argv[2]);
    J::joint.load(argv[3],argv[4]);
    const string initial="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    cout<<"{\"score_bytes\":"<<sizeof(int)<<",\"verification_bytes\":"<<sizeof(T::Mark)<<"}"<<endl;
    string s;
    while(getline(cin,s)){
        int seed;string u;istringstream in(s);
        if(!(in>>seed))return 4;
        mt19937 gen(seed);
        J::Job j;j.depth=4;j.config.q=4;
        j.past=janus::full::start(core::parse(initial));
        while(in>>u)janus::full::append(j.past,core::rules::parse_move(j.past.back().b,u));
        vector<int> list={0,1,2};shuffle(list.begin(),list.end(),gen);
        cout<<"{\"origins\":[";
        for(int k:list){if(k!=list.front())cout<<",";cell(j,k,gen);}
        cout<<"]}"<<endl;
    }
}
