#include "run.h"
using namespace e8;
int main(int argc,char**argv)try{
    need(argc==7,"arm d count ev q methods");
    initialize();string arm=argv[1];
    int d=stoi(argv[2]),limit=stoi(argv[3]),ev=stoi(argv[4]),q=stoi(argv[5]);
    auto list=methods(argv[6]); NoEvents obs;
    cout<<"game,group,d,eval,qdepth,method,value,key,n,q,ev,gen,edges,cuts,first,hits,prefix,scouts,reject,direct,inside,known,stronger,saved,retry,normal,probe,rework,narrow,middle,wide,change,reads,compatible,used,stores,joined,deferred,returned,outerProbe,outerRetry,ns,pv\n";
    for(auto&g:read(arm)){
        if(!limit--)break;
        vector<int> proved;
        auto snapshot=g.path.back();
        Search base(g.path,combined,q,ev==2?0:ev);
        for(int i=1;i<=d-2;i++)base.search(i);
        int expected=base.search(d).value;
        for(int m:list){
            auto t=clock_ns();
            auto r=run(g,d,m,ev,q,obs);
            auto dt=clock_ns()-t;
            auto b=g.path.back().b;
            for(int j=0;j<r.a.line.length;j++){
                int k=r.a.line.moves[j];
                b=core::play(b,core::rules::legal_move(b,k/512,(k/8)%64,k%8));
            }
            need(r.a.value==expected&&snapshot.b==g.path.back().b&&snapshot.hash==g.path.back().hash,"reference "+g.id+" "+to_string(m));
            int k=head(r.a);
            if(k>=0&&find(proved.begin(),proved.end(),k)==proved.end()){
                Search ref(g.path,cap|killer|history,q,ev==2?0:ev);
                auto& root=g.path.back().b;
                ref.path[1].b=core::play(root,core::rules::legal_move(root,k/512,(k/8)%64,k%8));
                ref.path[1].hash=core::rules::position_key(ref.path[1].b);
                Line line;
                need(-ref.visit(1,d-1,q,-infinity,infinity,false,line,obs)==expected,"child "+g.id);
                proved.push_back(k);
            }
            auto&s=r.t;auto&x=r.x;auto&e=r.e;
            need(x.part[0]+x.part[1]+x.part[2]==s.nodes&&x.queries==x.reject+x.direct+x.resolved+x.saves+e.research+x.deferred-x.returned&&s.nodes==s.edges+e.research+max(1,d-1),"conservation");
            cout<<g.id<<','<<g.group<<','<<d<<','<<ev<<','<<q<<','<<m<<','<<expected<<','<<k;
            for(U v:{s.nodes,s.qnodes,s.evals,s.generated,s.edges,s.cuts,s.first,s.hits,r.prefix,
                x.queries,x.reject,x.direct,x.resolved,x.known,x.stronger,x.saves,e.research,x.part[0],x.part[1],x.part[2],
                x.narrow,x.middle,x.wide,x.firstChange,x.reads,x.compatible,x.used,x.stores,x.joined,x.deferred,x.returned,x.outerProbe,x.outerRetry})cout<<','<<v;
            cout<<','<<dt<<',';for(int j=0;j<r.a.line.length;j++)cout<<r.a.line.moves[j]<<'.';
            cout<<'\n';
        }
    }
}catch(exception&e){cerr<<e.what()<<'\n';return 1;}
