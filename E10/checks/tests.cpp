#include "fixture.h"
#include "tree.h"
int method,shape;
int main()try{
    initialize();
    controls();
    U queries=0,visits=0,cuts=0,evictions=0;
    std::ifstream input("../../E7/data/reference.txt");
    string row;
    while(getline(input,row)||record<70){
        if(!input){
            const string positions[]={"4k1n1/8/8/8/8/8/8/R3K1N1 w Q - 0 1","4k1n1/8/8/8/8/8/8/R3K1N1 w Q - 10 8","8/7k/8/8/8/8/1P6/K7 w - - 0 56","3r3k/8/8/8/8/8/8/4K3 b - - 0 1"};
            row=positions[record-66]+"|"+(record==69?"d8d7 e1f1 d7d8":"")+"|4|0|0|0|";
        }
        record++;
        auto g=parse_reference(row);
        Path path=g.path;
        Ref ref=tree(path,g.d,g.q,g.e);
        restored(g.path,path);
        std::set<int> best;
        for(auto& [k,c]:ref.children)if(-c.v==ref.v)best.insert(k);
        if(record<=66)insist(ref.v==g.score&&best==g.best,"external minimax mismatch");
        for(shape=0;shape<4;shape++)for(int n:{4,1024,12}){
            U previous[25]{};
            for(method=0;method<25;method++){
                auto r=mem::solve(path,g.d,g.q,n==12&&g.e==0?2:g.e,method,n,shape);
                insist(r.answer.value==ref.v,"bounded value");
                ref.line(r.answer.line);
                restored(g.path,path);
                auto c=r.c;
                insist(c.reads==c.stores+c.used+c.reject,"access account");
                insist(c.untouched+c.once+c.many==c.stores,"lifetime coverage");
                cuts+=c.used;
                evictions+=c.evict;
                previous[method]=r.visits;
                if(method==4||method==5||method==6||method==22||method==24)insist(previous[1]==r.visits,"dual traversal");
                if(method==7)insist(previous[2]==r.visits,"latest traversal");
                mix(r.visits);mix(r.answer.value);
                for(int i=0;i<r.answer.line.length;i++)mix(r.answer.line.moves[i]);
                queries++;visits+=r.visits;
            }
        }
    }
    insist(record==70,"reference length");
    std::cout<<"PASS fixtures "<<record<<" expanded "<<expanded<<" methods 25 architectures 4 queries "<<queries<<" visits "<<visits<<" digest "<<digest<<"\n";
#ifndef FAST10
    insist(cuts&&evictions,"insufficient exercise");
    std::cout<<"PASS score cutoffs "<<cuts<<" evictions "<<evictions<<"\n";
#endif
}catch(std::exception&e){std::cout<<"REJECT fixture "<<record<<" method "<<method<<" arch "<<shape<<" "<<e.what()<<"\n";return 1;}
