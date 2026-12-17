// E20 diagnostic. One process and immutable weights. New job and worker per response.
#include "play.h"
#include <sstream>
using namespace janus::play;
using namespace std;
using core::U;
namespace full=janus::full;
const string initial="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
void janus::play::publish(const string&){throw logic_error("unexpected publication");}
string viewLine(const Line& l){
    string s="[";
    for(int j=0;j<l.length;j++)s+=(j?",\"":"\"")+uci(l.moves[j])+"\"";
    return s+"]";
}
template<bool Inspect>
void launch(Job& j,int advice,U seed){
    Counters q{};q.state=seed;Line line;U n=0;int v;Trace t;
    auto start=Clock::now();
    {
        auto worker=make_unique<Worker<Inspect>>(j);
        v=worker->one(advice,line,n,t,q);
    }
    auto time=chrono::duration_cast<chrono::nanoseconds>(Clock::now()-start).count();
    cout<<"{\"score\":"<<v<<",\"n\":"<<n<<",\"pv\":"<<viewLine(line)<<",\"ns\":"<<time;
    if constexpr(Inspect){
        cout<<",\"first\":\""<<uci(q.first)<<"\",\"cut\":"<<q.cut<<",\"qc\":"<<q.quietcut
            <<",\"stand\":"<<q.stand<<",\"scouts\":"<<q.scouts<<",\"changes\":"<<q.changes
            <<",\"evals\":"<<t.evals<<",\"hits\":"<<t.hits<<",\"retries\":"<<t.retries
            <<",\"tactical\":"<<t.qnodes<<",\"leaves\":[";
        for(int k=0;k<3;k++)cout<<(k?",":"")<<"["<<q.seen[k]<<","<<q.cp[k]<<","<<viewLine(q.saved[k])<<"]";
        cout<<"]";
    }
    cout<<"}"<<endl;
}
int main(int argc,char** argv){
    janus::initialize();
#ifdef HAS_MODEL
    if(argc!=3)return 2;
    weights.load(argv[1],argv[2]);
    cout<<neuro::identity;
#else
    if(argc!=1)return 2;
    cout<<"H";
#endif
    cout<<" "<<sizeof(Worker<false>)<<" "<<sizeof(Evaluator)<<" "<<sizeof(full::Frame)<<" "<<sizeof(Slot)<<endl;
    string s;
    while(getline(cin,s)){
        Job j;
        istringstream in(s);
        string option,advice,only;
        U seed;int inspect;
        if(!(in>>inspect>>seed>>j.depth>>j.config.q>>advice>>only))return 3;
        if(j.depth<1||j.depth>maxDepth||j.config.q<0||j.config.q>maxQ)return 4;
        j.past=full::start(core::parse(initial));
        while(in>>option)full::append(j.past,core::rules::parse_move(j.past.back().b,option));
        auto code=[&](string u){return janus::key(core::rules::parse_move(j.past.back().b,u));};
        int k=advice=="-"?-1:code(advice);
        if(only!="-")j.only.push_back(code(only));
        if(k>=0&&!j.allowed(k))return 5;
        if(inspect)launch<true>(j,k,seed);
        else launch<false>(j,k,seed);
    }
}
