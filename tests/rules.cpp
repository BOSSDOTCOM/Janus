#include <array>
#include <bit>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
struct Metrics { int calls[3]{},ends=0,tested=0,king=0,emits=0,slides=0; };
Metrics stats;
#define CORE_GEN_STAGE(stage) ++stats.calls[stage]
#define CORE_END_GEN() ++stats.ends
#define CORE_TEST(n) stats.tested+=(n)
#define CORE_KING_TEST() ++stats.king
#define CORE_GEN_EMIT(piece,promo,capture,special) ++stats.emits
#define CORE_SLIDE(f,s) ++stats.slides
#ifndef JANUS_HEADER
#define JANUS_HEADER "../engine/board.h"
#endif
#include JANUS_HEADER
using namespace core;
using namespace core::rules;
using std::string;
void check(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
constexpr auto start="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
template<class E,class Fn>
void rejects(Fn f){
    try{f();}catch(const E&){return;}
    throw std::runtime_error("expected refusal");
}
void malformed(){
    std::vector<string> errors{
        "",start+string(" extra"),"8/8/8/8/8/8/8/8 w - - 0 1","4k3/8/8/8/8/8/8/4K3 w - - 0",
        "4k3/8/8/8/8/8/8/4K3 w - - 0 0","4k3/8/8/8/8/8/8/4K3 w - - 0 -1",
        "4k3/8/8/8/8/8/8/4K3 w - - -0 1","4k3/8/8/8/8/8/8/4K3 w - - 2147483648 1",
        "4k3/8/8/8/8/8/8/4K3 w - - 0 7a","4k3/8/8/8/8/8/8/4K3 b - e6 0 1",
        "4k3/8/8/8/8/8/8/4K3 w - e6 0 1","4k3/8/8/8/8/8/8/4K3 r - - 0 1",
        "4k3/8/8/8/8/8/8/4K3 w K - 0 1","4k3/8/8/8/8/8/8/4K2R w KK - 0 1",
        "4k3/8/8/8/8/8/8/3KK3 w - - 0 1","4k3/8/8/8/8/8/8/P3K3 w - - 0 1",
        "4k3/8/8/8/8/8/8/13K3 w - - 0 1","4k3/8/8/8/8/8/8/4K4 w - - 0 1",
        "4k3/8/8/8/8/8/8/4K2x w - - 0 1","4k3/8/8/8/8/8/8/4K3/8 w - - 0 1",
        "4k3/8/8/8/8/8/8/4K3 w - - 0 +1","8/8/8/8/8/8/4k3/4K3 w - - 0 1",
        "4k3/8/8/8/8/8/4R3/4K3 w - - 0 1","4k3/8/8/8/8/P7/PPPPPPPP/4K3 w - - 0 1",
        "4k3/8/8/8/8/PPPPPPPP/RNBQKBNR/Q7 w - - 0 1",
        "4k3/8/8/3p4/8/8/8/4K3 w - d6 1 1","4k3/3r4/8/3p4/8/8/8/4K3 w - d6 0 1",
        "4k3/8/3N4/3p4/8/8/8/4K3 w - d6 0 1"
    };
    for(const auto& text:errors)rejects<std::invalid_argument>([&]{parse(text);});
    History h(parse(start),true);
    for(const char* move:{"e2e5","e1g1","a7a6","e2e4q","e2e4p","i2e4","e2","e2e4 ","0000"})
        rejects<std::invalid_argument>([&]{h.push(move);});
    rejects<std::out_of_range>([&]{h.pop();});
    check(h.ply()==0 && h.current()==parse(start),"malformed input mutated history");
    History max1(parse("4k3/8/8/8/8/8/8/4K3 b - - 2147483647 1"));
    History max2(parse("4k3/8/8/8/8/8/8/4K3 b - - 0 2147483647"));
    for(auto p:{&max1,&max2}){
        rejects<std::overflow_error>([&]{p->push("e8d8");});
        check(!p->ply(),"overflow mutated history");
    }
    std::cout<<"PASS "<<errors.size()<<" malformed FEN, 9 bad moves, 2 checked clock overflows, root underflow\n";
}
void history(){
    History h(parse(start),true);
    const char* cycle[]={"g1f3","g8f6","f3g1","f6g8"};
    std::vector<Board> boards{h.current()};
    std::vector<U> keys{h.key()};
    // Continue mechanically through automatic draws to stress reversible push/pop.
    for(int i=0;i<2048;i++){
        if(i==7)check(h.announced("f6g8").threefold && !h.status().now.threefold,"announced repetition");
        h.push(cycle[i%4]);
        boards.push_back(h.current());keys.push_back(h.key());
        check(h.key()==position_key(h.current()),"hash drift");
        check(parse(fen(h.current()))==h.current(),"representation");
        check(h.current().half==i+1 && h.current().full==1+(i+1)/2,"counter drift");
        if(i==7)check(h.occurrences()==3 && h.status().now.threefold,"third repetition");
        if(i==15)check(h.status().result==Result::fivefold && !h.status().now.threefold,"fivefold");
    }
    for(int i=2048;i>=1;i--){
        h.pop();
        check(h.current()==boards[i-1] && h.key()==keys[i-1] && h.ply()==std::size_t(i-1),"rollback");
        if(i==5)check(h.occurrences()==2,"popped frames leaked");
    }
    History absent(parse("4k3/8/8/8/8/8/R7/4K3 w - - 99 60"));
    check(!absent.status().repetition_history_known && !absent.status().now.fifty,"missing history");
    check(absent.announced("a2a3").fifty,"announced fifty");
    absent.push("a2a3");
    check(absent.status().now.fifty && absent.status().result==Result::ongoing,"fifty claim only");
    History seventyFive(parse("4k3/8/8/8/8/8/R7/4K3 w - - 149 80"));
    seventyFive.push("a2a3");
    check(seventyFive.status().result==Result::seventy_five,"automatic seventy-five");
    History mate(parse("7k/8/5KQ1/8/8/8/8/8 w - - 149 80"));
    mate.push("g6g7");check(mate.status().result==Result::mate,"mate first");
    History reset(parse("4k3/8/8/8/8/8/P7/4K3 w - - 99 60"));
    check(!reset.announced("a2a4").fifty,"pawn move must reset");
    reset.push("a2a4");
    check(reset.status().repetition_history_known && !reset.current().half,"irreversible horizon");
    for(auto entry:std::vector<std::pair<string,Result>>{
        {"7k/5Q2/6K1/8/8/8/8/8 b - - 0 1",Result::stalemate},
        {"4k3/8/8/8/8/8/8/4K3 w - - 0 1",Result::dead_material},
        {"4k3/8/8/8/8/8/8/1N2K3 w - - 0 1",Result::dead_material},
        {"4k3/8/8/8/8/8/8/1N2K1N1 w - - 0 1",Result::ongoing}}){
        check(History(parse(entry.first)).status().result==entry.second,"terminal fixture");
    }
    History lost(parse("4k3/8/8/8/8/8/8/4K2R w K - 0 1"));
    Board initial=lost.current();
    for(auto m:{"h1h2","e8d8","h2h1","d8e8"})lost.push(m);
    check(!same_position(initial,lost.current()) && lost.occurrences()==1,"lost rights");
    auto compare=[](const string& a,const string& b,bool equal){
        Board x=parse(a),y=parse(b);
        check(same_position(x,y)==equal && (position_key(x)==position_key(y))==equal,"repetition identity");
    };
    compare("4k3/8/8/r4pPK/8/8/8/8 w - f6 0 2","4k3/8/8/r4pPK/8/8/8/8 w - - 2 9",true);
    compare("4k3/8/8/5pPK/8/8/8/8 w - f6 0 2","4k3/8/8/5pPK/8/8/8/8 w - - 2 9",false);
    compare("4k3/8/8/5p1K/8/8/8/8 w - f6 0 2","4k3/8/8/5p1K/8/8/8/8 w - - 2 9",true);
    compare("4k3/8/8/8/8/8/8/4K3 w - - 0 1","4k3/8/8/8/8/8/8/4K3 b - - 0 1",false);
    std::cout<<"PASS 2048 reversible pushes and pops, hash, repetition identity, counter claims and terminals\n";
}
void hooks(){
    Board b=parse(start);
    stats={};
    Move moves[256];
    generate(b,moves);generate(b,moves,true);has_legal(b);
    check(stats.calls[0]==1 && stats.calls[1]==1 && stats.calls[2]==1 &&
          stats.ends==3 && stats.emits==20 && stats.tested==22 && stats.slides>0,"hook counts");
    b=parse("4k3/8/8/8/8/8/8/4K2R w K - 0 1");
    stats={};
    generate(b,moves);
    check(stats.ends==1 && stats.king==7,"king tests");
    std::cout<<"PASS optional instrumentation and early-exit scope\n";
}
int main(){
    try{init();malformed();history();hooks();}
    catch(const std::exception& e){std::cout<<"FAIL "<<e.what()<<'\n';return 1;}
}
