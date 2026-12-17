#define NOMINMAX
#include <windows.h>
#include "../engine/proof.h"
#include <iostream>
#include <chrono>
#ifdef COMPARE
#include "../out/e9/compact.h"
#endif
using namespace janus;
using namespace std;
int main()try{
    initialize();
    cerr<<"slot "<<sizeof(proof::detail::Slot)<<" worker "<<sizeof(proof::detail::Worker)<<'\n';
    string id,path;
    int d,q,e;
#ifdef COMPARE
    if(!SetThreadAffinityMask(GetCurrentThread(),16))return 3;
    vector<compact::Path> old;
    vector<full::Path> fresh;
    int score=0;U n0,n8;
    while(cin>>id>>score>>n0>>n8){
#else
    while(cin>>id>>d>>q>>e){
#endif
        getline(cin,path);istringstream seq(path);string u;
        auto g=full::start(core::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"));
        while(seq>>u)full::append(g,core::rules::parse_move(g.back().b,u));
#ifdef COMPARE
        fresh.push_back(g);old.emplace_back();
        for(auto&f:g)old.back().push_back({f.b,f.hash});
        compact::Search worker(old.back());
        for(int i=1;i<=3;i++)worker.search(i);
        auto a=worker.search(5);
        auto z=proof::solve(g,5);
        if(a.value!=score||z.answer.value!=score||z.visits!=n8||worker.stats.nodes!=n0)return 2;
#else
        auto z=proof::solve(g,d,q,e);
        cout<<id<<' '<<z.answer.value<<' '<<z.visits<<' ';
        for(int i=0;i<z.answer.line.length;i++)cout<<z.answer.line.moves[i]<<'.';
        cout<<'\n';
#endif
    }
#ifdef COMPARE
    if(old.size()!=32)return 4;
    auto sweep=[&](bool use){
        U sum=0;
        if(use)for(auto&g:fresh){
            auto r=proof::solve(g,5);
            sum=sum*71+r.visits+unsigned(r.answer.value)+r.answer.line.moves[0];
        }else for(auto&g:old){
            compact::Search s(g);
            for(int i=1;i<=3;i++)s.search(i);
            auto r=s.search(5);
            sum=sum*71+s.stats.nodes+unsigned(r.value)+r.line.moves[0];
        }
        return sum;
    };
    U truth[]={sweep(false),sweep(true)};
    cout<<"round,kind,leg,label,ns,sum\n";
    for(int r=0;r<4;r++)for(int h=0;h<2;h++){
        int ab=h^(r%2);
        for(int j=0;j<4;j++){
            bool b=bool(j==1||j==2)^bool((r+ab)%2);
            auto t=chrono::steady_clock::now();
            auto value=sweep(ab&&b);
            auto elapsed=chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now()-t).count();
            if(truth[ab&&b]!=value)return 5;
            cout<<r<<','<<(ab?"AB":"AA")<<','<<j<<','<<(b?'B':'A')<<','<<elapsed<<','<<value<<'\n';
        }
    }
#endif
}catch(exception& e){cerr<<e.what()<<'\n';return 1;}
