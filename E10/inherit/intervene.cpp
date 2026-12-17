#include "proof.h"
#include <cstring>
#include <iostream>
#include <set>
#include <memory>
#include "hook.h"
using namespace janus;
using namespace janus::probe::detail;
using namespace std;
using Path=full::Path;

string pv(const full::Line& l){
    string s;
    for(int i=0;i<l.length;i++)s+=to_string(l.moves[i])+'.';
    return s;
}
void verify(const Path& g,const full::Answer& a,int truth,set<int>& known){
    checkit(a.value==truth&&a.line.length>=1&&a.line.length<=horizon+1);
    full::Search ref(g,full::cap|full::killer|full::history);
    for(int p=0;p<=a.line.length;p++){
        auto& board=ref.path[p].b;
        auto check=core::checkers(board);
        if(p==a.line.length){
            int v;
            if(!core::exists_known(board,check))v=check?p-mate:0;
            else if(ref.draw(p))v=0;
            else {checkit(p==horizon+1||(p==horizon&&!check));v=evaluate(board);}
            checkit(v==(p%2?-truth:truth));
            break;
        }
        checkit(!ref.draw(p));
        int k=a.line.moves[p];
        auto m=core::rules::legal_move(board,k/512,(k/8)%64,k%8);
        checkit(p<horizon||check||m.capture||m.promo);
        auto& next=ref.path[p+1];
        next.b=core::play(board,m);
        next.hash=core::rules::position_key(next.b);
    }
    if(known.insert(a.line.moves[0]).second){
        full::Line test;
        full::NoEvents obs;
        int v=ref.visit(1,horizon-1,1,-truth-1,-truth+1,false,test,obs);
        checkit(v==-truth);
    }
}
void one(const string& id,const Path& g){
    auto native=proof::solve(g,horizon);
    set<int> known;
    target=nullptr;
    snapshot=nullptr;
    eligible.clear();
    auto issue=[&](int policy,int transfer){
        found=false;mode=policy;mask=transfer;applied[0]=applied[1]=0;
        auto r=probe::solve(g,horizon);
        checkit(found==bool(target));
        verify(g,r.answer,native.answer.value,known);
        auto emit=[&](auto x){cout<<','<<x;};
        cout<<id;emit(policy);emit(transfer);emit(r.answer.value);emit(r.visits);emit(pv(r.answer.line));
        emit(applied[0]);emit(applied[1]);emit(eligible.size());
        if(target){
            auto& s=*target;
            emit(s.start);emit(s.ply);emit(s.d);emit(s.a);emit(s.b);emit(s.lo);emit(s.hi);emit(s.path);
            emit(snapshot->delta);emit(snapshot->bound.score);emit(snapshot->bound.backed);emit(pv(snapshot->line));
        }else for(int i=0;i<12;i++)emit("");
        cout<<'\n';
        return r;
    };
    auto h=issue(0,0);
    checkit(h.visits==native.visits&&pv(h.answer.line)==pv(native.answer.line));
    for(int m=1;m<=3;m++)issue(m,0);
    if(eligible.empty())return;
    int top=0;
    for(auto& s:eligible)top=max(s.d,top);
    vector<Site> options;
    for(auto& s:eligible)if(s.d==top)options.push_back(s);
    auto selected=options[stoull(id,nullptr,16)%options.size()];
    auto z=make_unique<Snapshot>();
    target=&selected;snapshot=z.get();
    auto r=issue(0,-1);
    checkit(z->ready&&z->delta>0);
    checkit(selected.hi<=selected.a ? z->bound.score<=selected.a : z->bound.score>=selected.b);
    auto all=issue(0,31);
    checkit(all.visits+z->delta==r.visits&&pv(all.answer.line)==pv(r.answer.line));
    if(all.visits!=h.visits){
        auto back=issue(0,32);
        checkit(back.visits==h.visits&&pv(back.answer.line)==pv(h.answer.line));
        for(int k=1;k<31;k++)issue(0,k);
    }
    target=nullptr;snapshot=nullptr;
}
int main(int argc,char**argv){
    initialize();
    checkit(argc==2);
    horizon=stoi(argv[1]);
    cerr<<"slot "<<sizeof(Slot)<<" augmented worker "<<sizeof(Worker)<<'\n';
    string id,moves;
    cout<<"game,rule,mask,score,n,pv,lower,upper,eligible,start,p,d,a,b,lo,hi,path,extra,bound,exact,line\n";
    while(cin>>id){
        getline(cin,moves);
        auto g=full::start(core::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"));
        istringstream seq(moves);
        string s;
        while(seq>>s)full::append(g,core::rules::parse_move(g.back().b,s));
        one(id,g);
    }
}
