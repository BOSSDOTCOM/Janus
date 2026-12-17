#include "janus_e8_channel.h"
using namespace e7;

void install(Search& out,const Search& old,const Search& next,int mask){
    out.previous=(mask&1?next:old).previous;
    copy_n((mask&2?next:old).table,2048,out.table);
    for(int i=0;i<maxply;i++)copy_n((mask&4?next:old).killers[i],2,out.killers[i]);
    for(int i=0;i<2;i++)copy_n((mask&8?next:old).hist[i],4096,out.hist[i]);
}

struct Trial{
    int value,key,align,conflict,ply,principal,hint;
    U visits,evals,cutoffs,first;
};
Trial run(const Search& old,const Search& next,int d,int mask,bool ttFirst){
    Search s(old.past);
    install(s,old,next,mask);
    s.ttFirst=ttFirst;
    auto r=s.search(d);
    Report info;info.answer=r;verify(s.past,info);
    return {r.value,head(r),s.align,s.conflict,s.firstPly,s.firstPv,s.firstTt,
        s.stats.nodes,s.stats.evals,s.stats.cuts,s.stats.first};
}

int main(){
    initialize();auto games=e7::read("train");
    need(games.size()==1024,"E8 train");
    cout<<"game,group,d,mask,prefix,acquire,score,oldpv,newpv,visits,key,evals,cutoffs,first,agree,conflicts,firstPly,pv,tt,ttVisits,ttKey,ttConflicts\n";
    for(int d:{4,5})for(int i=0;i<128;i++){
        auto& g=games[i];Search old(g.path),next(g.path);
        for(int j=1;j<=d-2;j++)old.search(j);
        install(next,old,old,0);
        next.search(d-1);
        int score=unused;
        for(int mask=0;mask<16;mask++){
            Trial x=run(old,next,d,mask,false);
            if(!mask)score=x.value;
            need(score==x.value,"score");
            Trial y=x;
            if(x.conflict){
                y=run(old,next,d,mask,true);
                need(y.value==score&&y.conflict&&y.ply==x.ply&&y.principal==x.principal&&y.hint==x.hint,"priority");
            }
            cout<<g.id<<','<<g.group<<','<<d<<','<<mask<<','<<old.stats.nodes<<','<<next.stats.nodes<<','<<score<<','
                <<old.previous.moves[0]<<','<<next.previous.moves[0]<<','<<x.visits<<','<<x.key<<','<<x.evals<<','
                <<x.cutoffs<<','<<x.first<<','<<x.align<<','<<x.conflict<<','<<x.ply<<','<<x.principal<<','<<x.hint<<','
                <<y.visits<<','<<y.key<<','<<y.conflict<<'\n';
        }
        cout.flush();
    }
}
