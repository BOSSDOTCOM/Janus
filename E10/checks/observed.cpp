#include "fixture.h"
#include "tree.h"
#include "hook.h"
#include "observer.h"
using namespace mem;
int main()try{
    initialize();
    std::ifstream input("../../E7/data/reference.txt");string row;
    U tested=0;
    while(getline(input,row)||record<70){
        if(!input){
            const string positions[]={"4k1n1/8/8/8/8/8/8/R3K1N1 w Q - 0 1","4k1n1/8/8/8/8/8/8/R3K1N1 w Q - 10 8","8/7k/8/8/8/8/1P6/K7 w - - 0 56","3r3k/8/8/8/8/8/8/4K3 b - - 0 1"};
            row=positions[record-66]+"|"+(record==69?"d8d7 e1f1 d7d8":"")+"|4|0|0|0|";
        }
        record++;
        auto g=parse_reference(row);
        auto path=g.path;
        Ref ref=tree(path,g.d,g.q,g.e);whole=&ref;
        int score=ref.v;
        for(bool signature:{false,true}){
            collide=signature;
            for(int style:{0,1,2,3}){
                auto run=[&]<int M>(){
                    auto z=std::make_unique<mem::Worker<M>>(path,g.q,g.e,4,style);
                    Line line;
                    auto go=[&](int a,int b){
                        auto r=z->prove(0,g.d,g.q,a,b,true,line);
                        validate(r.score,a,b,score);
                        tested++;
                        restored(g.path,path);
                        insist(z->state.path[0].b==g.path.back().b,"parent");
                    };
                    for(int a:{score-1,score,score+10})go(a,a+1);
                    go(-32000,32000);
                    go(score-1,score+1);
                    stop=1;
                    try{go(-32000,32000);insist(false,"missed interruption");}
                    catch(Stop&){interruptions++;restored(g.path,path);}
                };
                auto all=[&]<int... I>(std::integer_sequence<int,I...>){(run.operator()<I>(),...);};
                all(std::make_integer_sequence<int,25>{});
            }
        }
    }
    std::cout<<"PASS records "<<record<<" queries "<<tested<<" internal returns "<<observed<<" certified "<<good<<" interrupted "<<interruptions<<"\n";
}catch(std::exception&e){std::cout<<"REJECT record "<<record<<" "<<e.what()<<"\n";return 1;}
