#include "../engine/deferred.h"
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
using namespace janus;
static void require(bool v){if(!v)throw std::runtime_error("tactical regression");}
struct Row{int move,ply,lo,hi,ev,result,cut,state;};
struct Stop{};
struct Trace:Silent {
    std::vector<Row> rows;
    int stop=-1;
    void enter(int i,int m,int ply,int a,int b){
        if(i==stop)throw Stop{};
        const auto& x=rows.at(i);
        require(x.move==m&&x.ply==ply&&x.lo==a&&x.hi==b);
    }
    void leave(int i,int ev,int v,int cut,int state){
        const auto& x=rows.at(i);
        require(x.ev==ev&&x.result==v&&x.cut==cut&&x.state==state);
    }
    void restored(const Board& b,Move m,const Board& child){require(child==core::play(b,m));}
};
template<class P> void check(const Board& input,int d,int lo,int hi,Result expected,Trace& trace){
    Board b=input;
    if(expected.nodes>1){
        trace.stop=expected.nodes-1;
        bool stopped=false;
        try{run<P>(b,d,lo,hi,trace);}catch(Stop&){stopped=true;}
        require(stopped&&b==input);
    }
    trace.stop=-1;
    require(run<P>(b,d,lo,hi,trace)==expected&&b==input);
}
int main(int argc,char** argv)try{
    require(argc==2);
    initialize();
    std::ifstream boards(std::string(argv[1])+"/roots.txt"),trace(std::string(argv[1])+"/trace.txt");
    std::string line;int cases=0,nodes=0;
    while(std::getline(boards,line)){
        auto b=core::parse(line.substr(line.rfind('|')+1));
        for(int task:{0,1,2}){
            int d=task?4:2,a=task==2?-1:-infinity,h=task==2?0:infinity;
            Result r;Trace t;
            trace>>r.score>>r.nodes>>r.cuts>>r.evals;
            require(trace&&r.nodes>0&&r.nodes<1000000);
            t.rows.resize(r.nodes);
            for(auto&x:t.rows)require(bool(trace>>x.move>>x.ply>>x.lo>>x.hi>>x.ev>>x.result>>x.cut>>x.state));
            check<Legal>(b,d,a,h,r,t);check<Deferred>(b,d,a,h,r,t);
            require(tactical(b,d,a,h)==r&&delayed(b,d,a,h)==r);
            ++cases;nodes+=r.nodes;
        }
    }
    require(cases==720&&!(trace>>line));
    auto mateBoard=core::parse("7k/6Q1/6K1/8/8/8/8/8 b - - 0 1");
    require(delayed(mateBoard,0).score==-mate);
    auto stale=core::parse("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1");
    require(delayed(stale,0,-1,0).score==0&&delayed(stale,4,-2000,-1999).evals==0);
    for(auto limits:std::vector<std::array<int,3>>{{5,0,1},{-1,0,1},{4,1,1},{4,-32001,1},{4,0,32001}}){
        bool rejected=false;
        try{tactical(stale,limits[0],limits[1],limits[2]);}catch(std::invalid_argument&){rejected=true;}
        require(rejected);
    }
    std::cout<<"PASS "<<cases<<" ordered cases and "<<nodes<<" visits per provider\n";
    return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
