// Setup only. No search. Compile against a checked local copy of an E20 player's play.h.
#include "play.h"
#include <sstream>
#include <algorithm>
#include <cstdint>
using namespace janus::play;
using namespace std;
void janus::play::publish(const string&){throw logic_error("publication");}
using W=Worker<false>;
constexpr int loops=512,views=16384;
template<class T> inline void visible(const T& x){asm volatile(""::"m"(x):"memory");}
auto ns(Clock::duration x){return chrono::duration_cast<chrono::nanoseconds>(x).count();}
__attribute__((noinline)) W* make(Job& job){
    W* s=new W(job);
    visible(*s);
    return s;
}
__attribute__((noinline)) void release(W* s){delete s;}
void measure(Job& j){
    auto a=Clock::now();
    // Includes object and vector allocation, destruction, and the two barriers.
    for(int i=0;i<loops;++i)release(make(j));
    auto total=ns(Clock::now()-a);
    long long prep=0,drop=0;
    a=Clock::now();
    for(int i=0;i<loops;++i){
        W* s=make(j);
        auto b=Clock::now();
        release(s);
        auto c=Clock::now();
        prep+=ns(b-a);
        drop+=ns(c-b);
        a=c;
    }
    cout<<"["<<total<<","<<prep<<","<<drop<<"]";
}
long long initial(Job& j){
#if defined(EXACT_INPUT) && POLICY==1
    Evaluator u{true};
    auto a=Clock::now();
    for(int i=0;i<views;++i){
        const auto& b=j.past.back().b;
        u.start(b);
        visible(u.states[0]);
    }
    return ns(Clock::now()-a);
#else
    (void)j;
    return 0;
#endif
}
int main(int argc,char**argv){
    try{
#ifdef HAS_WEIGHTS
        if(argc!=3)return 4;
        weights.load(argv[1],argv[2]);
#else
        if(argc!=1)return 4;
#endif
        janus::initialize();
        cout<<"["<<sizeof(W)<<","<<sizeof(Slot)<<","<<sizeof(Evaluator)<<","<<loops<<","<<views<<"]"<<endl;
        string input;
        while(getline(cin,input)){
            Job j;
            j.past=janus::full::start(core::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"));
            istringstream command(input);
            int mode;string v;
            if(!(command>>mode)||mode<0||mode>2)return 3;
            while(command>>v)janus::full::append(j.past,core::rules::parse_move(j.past.back().b,v));
            auto s=make(j);
            int score=s->probe20();
            release(s);
            cout<<"["<<score;
            if(mode){
                if(mode==1)for(int size:{4092,0}){j.config.slots=size;cout<<",";measure(j);}
                else for(int size:{0,4092}){j.config.slots=size;cout<<",";measure(j);}
                auto n=initial(j);
                cout<<","<<n;
            }
            cout<<"]"<<endl;
        }
    }catch(const exception& e){cerr<<e.what()<<endl;return 2;}
}
