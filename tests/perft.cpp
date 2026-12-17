// Adapted from E5/core_check.cpp. Build and verify with tests/kernel_verify.py.
// Standard perft reference positions and counts are cited in E6/Kernel.md.
#ifndef JANUS_HEADER
#define JANUS_HEADER "../engine/board.h"
#endif
#include JANUS_HEADER
#include <iostream>
#include <algorithm>
#include <vector>
#include <array>
using namespace core;
using std::string;
void require(bool ok,const string& label){
    if(!ok)throw std::runtime_error(label);
}
string uci(Move m){
    auto square=[](int s){return string{char('a'+s%8),char('1'+s/8)};};
    return square(m.from)+square(m.to)+(m.promo?string(1," nbrq"[m.promo]):"");
}
U scalar(int f,int s,U o){
    int offsets[2][4]={{-8,-1,1,8},{-9,-7,7,9}};
    U a=0;
    for(int delta:offsets[f]){
        int prev=s;
        for(int t=s+delta;unsigned(t)<64 && std::abs(prev%8-t%8)<=1;t+=delta){
            a|=U(1)<<t;
            if(o&(U(1)<<t))break;
            prev=t;
        }
    }
    return a;
}
void sliders(){
    std::vector<bool> seen(107648);
    for(int f=0;f<2;f++)for(int s=0;s<64;s++){
        U m=relevant(f,s),actual=0;
        for(int b=0;b<64;b++)if(scalar(f,s,U(1)<<b)!=scalar(f,s,0))actual|=U(1)<<b;
        require(actual==m,"relevant bits");
        U o=0;
        do {
            unsigned i=core::index(f,s,o);
            require(i<seen.size() && !seen[i],"index collision");
            seen[i]=true;
            require(slide(f,s,o)==scalar(f,s,o) && slide(f,s,o|~m)==scalar(f,s,o|~m),"lookup");
            o=(o-m)&m;
        }while(o);
    }
    require(std::count(seen.begin(),seen.end(),true)==107648,"index gap");
    std::cout<<"PASS 107648 slider indices and endpoints\n";
}
U positions=0,edges=0;
void valid(const Board& b){
    U occupied=0;
    for(int c=0;c<2;c++){
        U ours=0;
        for(U mask:b.bb[c]){
            if(mask&occupied)throw std::runtime_error("overlap");
            ours|=mask;occupied|=mask;
        }
        if(ours!=b.colors[c] || !std::has_single_bit(b.bb[c][5]))throw std::runtime_error("color or king");
    }
    if((b.bb[0][0]|b.bb[1][0])&0xff000000000000ffULL)throw std::runtime_error("promotion");
    if(geometry::attackers(b,b.side,std::countr_zero(b.bb[1-b.side][5]),occ(b)))
        throw std::runtime_error("own king left attacked "+fen(b));
}
int lists(const Board& b,Move* moves){
    ++positions;
    Move forcing[256];
    int n=generate(b,moves),m=generate(b,forcing,true),j=0;
    require(has_legal(b)==(n!=0),"terminal");
    U c=checkers(b);
    Move known[256];
    require(exists_known(b,c)==(n!=0),"known terminal");
    require(generate_known(b,known,false,c)==n && std::equal(moves,moves+n,known),"known all");
    require(generate_known(b,known,true,c)==m && std::equal(forcing,forcing+m,known),"known tactical");
    bool check=in_check(b);
    for(int i=0;i<n;i++){
        Move a=moves[i];
        require(a.capture==(a.victim<6),"capture flag");
        if(check||a.capture||a.promo){
            require(j<m && a==forcing[j],"tactical subsequence");
            ++j;
        }
    }
    require(j==m,"tactical surplus");
    return n;
}
U visit(const Board& b,int depth){
    Board before=b;
    require(parse(fen(b))==b,"FEN state");
    U key=rules::position_key(b);
    Move moves[256];
    int n=lists(b,moves);
    U count=0;
    for(int i=0;i<n;i++){
        ++edges;
        Board z=play(b,moves[i]);
        valid(z);
        if(rules::update_key(key,b,moves[i],z)!=rules::position_key(z))
            throw std::runtime_error("hash disagreement");
        count+=depth==1?1:visit(z,depth-1);
        if(!(b==before))throw std::runtime_error("parent changed");
    }
    return count;
}
void probe(string position,string move,bool expected,string next=""){
    Board p=parse(position);
    valid(p);
    Move moves[256];
    int n=lists(p,moves),found=0;
    for(int i=0;i<n;++i)if(uci(moves[i])==move){
        ++found;
        Board z=play(p,moves[i]);
        valid(z);
        if(!next.empty())require(fen(z)==next,move+" got "+fen(z));
    }
    require(found==int(expected),"legality "+move);
    require(fen(p)==position,"restoration");
}
int main(){
    try{
        init();
        std::cout<<"Backend "<<(geometry::bmi2?"bmi2":"portable")<<'\n';
        sliders();
        struct Case { const char* name; const char* start; int depth; U expected; };
        Case examples[]={
            {"initial","rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",4,197281},
            {"kiwipete","r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",3,97862},
            {"endgame","8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",4,43238},
            {"castle","r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1",4,422333},
            {"promotion","rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8",3,62379},
            {"middlegame","r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10",3,89890},
            {"many moves","R6R/3Q4/1Q4Q1/4Q3/2Q4Q/Q4Q2/pp1Q4/kBNN1KB1 w - - 1 1",3,19073},
            {"two EP candidates","r3k2r/8/8/8/3pPp2/8/8/R3K1RR b KQkq e3 0 1",3,20501},
            {"many promotions","n1n5/PPPk4/8/8/8/8/4Kppp/5N1N b - - 0 1",3,9483},
            {"EP in check","8/7p/p5pb/4k3/P1pPn3/8/P5PP/1rB2RK1 b - d3 0 28",4,67197}
        };
        for(auto t:examples){
            auto b=parse(t.start);
            valid(b);
            require(fen(b)==t.start,"root FEN");
            U found=visit(b,t.depth);
            std::cout<<t.name<<" depth "<<t.depth<<" got "<<found<<" expected "<<t.expected<<'\n';
            require(found==t.expected,"perft");
        }
        std::cout<<"PASS perft "<<positions<<" internal boards "<<edges<<" copied edges\n";
        probe("4k3/8/8/r4pPK/8/8/8/8 w - f6 0 1","g5f6",false);
        probe("4k3/8/8/3pP3/4K3/8/8/8 w - d6 0 2","e5d6",true,
              "4k3/8/3P4/8/4K3/8/8/8 b - - 0 2");
        probe("2k5/2n5/8/8/4K3/8/8/2R5 w - - 1 2","e4d5",false);
        probe("k4r2/8/8/8/8/8/8/4K2R w K - 0 1","e1g1",false);
        probe("k3r3/8/8/8/8/8/8/4K2R w K - 0 1","e1g1",false);
        probe("r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 3 7","e8c8",true,
              "2kr3r/8/8/8/8/8/8/R3K2R w KQ - 4 8");
        probe("r3k2r/1P6/8/8/8/8/8/4K3 w kq - 0 8","b7a8n",true,
              "N3k2r/8/8/8/8/8/8/4K3 b k - 0 8");
        probe(examples[0].start,"e2e4",true,
              "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1");
        Board mate=parse("7k/6Q1/6K1/8/8/8/8/8 b - - 0 1");
        Board stale=parse("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1");
        require(!has_legal(mate) && !has_legal(stale) && in_check(mate) && !in_check(stale),"terminal controls");
        std::cout<<"PASS 8 move probes and mate/stalemate controls. Board "<<sizeof(Board)<<" Move "<<sizeof(Move)<<" bytes\n";
    }catch(const std::exception& e){
        std::cout<<"FAIL "<<e.what()<<'\n';
        return 1;
    }
}


