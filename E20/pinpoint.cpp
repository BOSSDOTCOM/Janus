// Deterministic audit only. A path here denotes a standing option of one particular tree.
#include "play.h"
#include <sstream>
using namespace janus::play;
using namespace std;
void janus::play::publish(const string&){throw logic_error("publication");}
void solve(Job& job,int score){
    changeTo=score;
    reads=0;
    Trace t; Counters q{}; Line line; core::U n=0;
    auto w=make_unique<Worker<true>>(job);
    auto v=w->one(-1,line,n,t,q);
    if(t.probes||t.writes||t.hits||!line.length)throw logic_error("slot or move");
    cout<<"["<<v<<","<<reads<<","<<n<<",[";
    for(int i=0;i<line.length;i++)cout<<(i?",":"")<<"\""<<uci(line.moves[i])<<"\"";
    cout<<"]]";
}
int main(int argc,char**argv){
#ifdef HAS_WEIGHTS
    if(argc!=3)return 2;
    weights.load(argv[1],argv[2]);
#else
    (void)argv;
    if(argc!=1)return 2;
#endif
    janus::initialize();
    string input;
    while(getline(cin,input)){
        Job j;
        j.depth=4;
        j.config.slots=0;
        j.past=janus::full::start(core::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"));
        istringstream src(input);
        string m;int obs,ply;
        if(!(src>>expectedStatic>>obs>>ply)||ply<4||ply>8)return 3;
        pathCode.clear();
        for(int k=0;k<ply;k++){
            unsigned short id;
            if(!(src>>id))return 3;
            pathCode.push_back(id);
        }
        while(src>>m)janus::full::append(j.past,core::rules::parse_move(j.past.back().b,m));
        cout<<"[";
        solve(j,expectedStatic);cout<<",";
        solve(j,-26000);cout<<",";
        solve(j,26000);
        if(abs(obs)<=26000){cout<<",";solve(j,obs);}
        cout<<"]"<<endl;
    }
}
