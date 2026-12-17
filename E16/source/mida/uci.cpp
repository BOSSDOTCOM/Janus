#include "play.h"
#include <mutex>

namespace janus::play {
using namespace std;
const string startFen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
mutex output;
void publish(const string& line){
    lock_guard lock(output);
    cout<<line<<endl;
}
using Tokens=vector<string>;
static int number(const string& s,int low=0,int high=100000000){
    int z=0;
    auto r=from_chars(s.data(),s.data()+s.size(),z);
    if(r.ec!=errc{}||r.ptr!=s.data()+s.size()||z<low||z>high)throw invalid_argument("numeric limit");
    return z;
}
static full::Path position(const Tokens& t){
    size_t i=2;
    string s;
    if(t.at(1)=="startpos")s=startFen;
    else if(t[1]=="fen"){
        for(;i<8;++i)s+=t.at(i)+" ";
    }else throw invalid_argument("position");
    auto p=full::start(core::parse(s));
    if(i<t.size()&&t[i++]!="moves")throw invalid_argument("moves expected");
    for(;i<t.size();++i)full::append(p,core::rules::parse_move(p.back().b,t[i]));
    if(p.back().b.full>2000000000||p.back().b.half>2000000000)throw invalid_argument("counters");
    return p;
}
static void configure(Options& c,const Tokens& t){
    if(t.size()!=5||t[1]!="name"||t[3]!="value")throw invalid_argument("option");
    auto& name=t[2];auto& val=t[4];
    auto choice=[&](string a,string b){
        if(val!=a&&val!=b)throw invalid_argument("choice");
        return val==a;
    };
    if(name=="Entries")c.slots=number(val,0,262144);
    else if(name=="Tactical")c.q=number(val,0,maxQ);
    else if(name=="MoveOverhead")c.overhead=number(val,0,5000);
    else if(name=="Evaluation")c.positional=choice("Positional","Material");
    else if(name=="Memory")c.strict=choice("Strict","Conditional");
    else if(name=="Schedule")c.skip=choice("Skip","Sequential");
    else if(name=="Diagnostics")c.diagnostics=choice("true","false");
    else throw invalid_argument("unknown option");
}
static void limits(Job& j,const Tokens& t){
    int fixed=-1,left=-1,inc=0,moves=0;
    auto& b=j.past.back().b;
    bool depth=false;
    for(size_t i=1;i<t.size();++i){
        string k=t[i];
        if(k=="infinite"){j.infinite=true;continue;}
        if(k=="searchmoves"){
            size_t start=i;
            while(i+1<t.size()&&t[i+1].size()>=4&&t[i+1][1]>='1'&&t[i+1][1]<='8')
                j.only.push_back(key(core::rules::parse_move(b,t[++i])));
            if(start==i)throw invalid_argument("empty subset");
            continue;
        }
        auto& v=t.at(++i);
        if(k=="depth"){j.depth=number(v,1,maxDepth);depth=true;}
        else if(k=="nodes"){
            auto r=from_chars(v.data(),v.data()+v.size(),j.nodes);
            if(!j.nodes||r.ec!=errc{}||r.ptr!=v.data()+v.size())throw invalid_argument("nodes");
        }else if(k=="movetime")fixed=number(v);
        else if(k=="movestogo")moves=number(v,1);
        else if(k=="wtime"||k=="btime"){int n=number(v);if((k=="btime")==bool(b.side))left=n;}
        else if(k=="winc"||k=="binc"){int n=number(v);if((k=="binc")==bool(b.side))inc=n;}
        else throw invalid_argument("unsupported limit");
    }
    if(!depth)j.config.skip=false;
    if(t.size()==1)j.infinite=true;
    if(!j.infinite)j.budget(fixed,left,inc,moves);
}
static void think(shared_ptr<Job> j){
    int move=-1;
    try{
        Move legal[256];
        int n=core::generate(j->past.back().b,legal);
        for(int i=0;i<n;++i)if(j->allowed(key(legal[i]))){move=key(legal[i]);break;}
        if(j->config.diagnostics)publish("info string fallback_us "+to_string(j->elapsed()));
        if(j->config.diagnostics)make_unique<Worker<true>>(*j)->execute(move);
        else make_unique<Worker<false>>(*j)->execute(move);
    }catch(const exception&){publish("info string search failed");}
    if(j->infinite)while(!j->stopped.load())this_thread::sleep_for(ms(1));
    publish("bestmove "+uci(move));
}
static void handshake(){
    publish("id name Janus 0.1\nid author Project Janus\n"
        "option name Entries type spin default 4092 min 0 max 262144\n"
        "option name Tactical type spin default 4 min 0 max 4\n"
        "option name MoveOverhead type spin default 5 min 0 max 5000\n"
        "option name Evaluation type combo default Positional var Material var Positional\n"
        "option name Memory type combo default Conditional var Strict var Conditional\n"
        "option name Schedule type combo default Sequential var Sequential var Skip\n"
        "option name Diagnostics type check default false\nuciok");
}
void loop(){
    Options options;
    auto game=full::start(core::parse(startFen));
    shared_ptr<Job> active;
    thread worker;
    auto stop=[&]{
        if(worker.joinable()){active->stopped.store(true);worker.join();}
        active.reset();
    };
    string s;
    while(getline(cin,s)){
        auto start=Clock::now();
        istringstream stream(s);
        Tokens t;
        for(string w;stream>>w;)t.push_back(w);
        if(t.empty())continue;
        auto& k=t[0];
        try{
            if(k=="uci")handshake();
            else if(k=="isready")publish("readyok");
            else if(k=="quit")break;
            else if(k=="stop")stop();
            else if(k=="ucinewgame"){stop();game=full::start(core::parse(startFen));}
            else if(k=="position"){stop();game=position(t);}
            else if(k=="setoption"){stop();configure(options,t);}
            else if(k=="go"){
                stop();
                active=make_shared<Job>();
                active->start=start;
                active->config=options;
                active->past=game;
                limits(*active,t);
                worker=thread(think,active);
            }
        }catch(const exception&){
            publish("info string rejected "+k);
            if(k=="go")publish("bestmove 0000");
        }
    }
    stop();
}
}
int main(){janus::initialize();janus::play::loop();}
