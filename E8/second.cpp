#include "secondrun.h"
using namespace e8;
int main(int argc,char**argv)try{
    need(argc==7,"arm d count eval scout methods");
    initialize();string arm=argv[1];
    int d=stoi(argv[2]),limit=stoi(argv[3]),ev=stoi(argv[4]),pvs=stoi(argv[5]);
    auto list=methods(argv[6]);
    NoEvents obs;
    cout<<"game,group,d,eval,pvs,method,value,key,n,q,ev,gen,scored,edges,see,cuts,first,hits,low,high,exact,prefix,scouts,raises,again,redo,probe,demoted,disputes,eligible,alarms,wait,agree,conflict,refute,rankSum,ranks,depths,ns,pv\n";
    for(auto&g:read(arm)){
        if(!limit--)break;
        int expected=99999;vector<int> proved;
        auto snapshot=g.path.back();
        Search base(g.path,combined,1,ev==2?0:ev);
        for(int i=1;i<=d-2;i++)base.search(i);
        expected=base.search(d).value;
        for(int m:list){
            auto t=clock_ns();
            auto r=run(g,d,m,ev,pvs,obs);
            auto dt=clock_ns()-t;
            verify(g,r);
            need(r.a.value==expected&&snapshot.b==g.path.back().b&&snapshot.hash==g.path.back().hash,"reference "+g.id+" "+to_string(m));
            int k=head(r.a);
            if(find(proved.begin(),proved.end(),k)==proved.end()){
                certificate(g,d,ev,k,expected);proved.push_back(k);
            }
            auto&s=r.t;auto&x=r.e;
            cout<<g.id<<','<<g.group<<','<<d<<','<<ev<<','<<pvs<<','<<m<<','<<expected<<','<<k;
            for(U v:{s.nodes,s.qnodes,s.evals,s.generated,s.scored,s.edges,s.exchanges,s.cuts,s.first,s.hits,s.low,s.high,s.exact,r.prefix,
                x.scouts,x.raises,x.research,x.revisits,x.probeWork,x.demoted,x.disputes,x.eligible,x.alarms,x.wait,x.agree,x.conflict,x.refute,x.rankSum})cout<<','<<v;
            cout<<',';for(auto v:x.rankBins)cout<<v<<'.';
            cout<<',';for(auto v:x.byDepth)cout<<v<<'.';
            cout<<','<<dt<<',';for(int j=0;j<r.a.line.length;j++)cout<<r.a.line.moves[j]<<'.';
            cout<<'\n';
        }
    }
}catch(exception&e){cerr<<e.what()<<'\n';return 1;}
