// Exploratory training only. No timings and no fitted gate.
#include "experiment.h"
using namespace e7;
void transfer(Search& s,const Search& fresh,const Search& old,int mask){
    s.previous=(mask&1?fresh:old).previous;
    copy_n((mask&2?fresh:old).table,2048,s.table);
    for(int i=0;i<maxply;i++)copy_n((mask&4?fresh:old).killers[i],2,s.killers[i]);
    for(int i=0;i<2;i++)copy_n((mask&8?fresh:old).hist[i],4096,s.hist[i]);
}
int main(){
    initialize();
    cout<<"game,d,mode,mask,score,key,prefix,price,last,exchange\n";
    for(int d:{4,5})for(auto& g:read("train")){
        int goal=99999;
        for(int use:{0,see}){
            int flags=combined|use;
            Search old(g.path,flags),fresh(g.path,flags);
            for(int i=1;i<=d-2;i++)need(old.search(i).value==fresh.search(i).value,"prefix");
            fresh.search(d-1);
            for(int mask=0;mask<16;mask++){
                if(use&&mask&&mask!=15)continue;
                Search s(g.path,flags);
                transfer(s,fresh,old,mask);
                s.final=true;
                Report r;r.answer=s.search(d);verify(g.path,r);
                if(goal==99999)goal=r.answer.value;
                need(goal==r.answer.value,"mixture score");
                cout<<g.id<<','<<d<<','<<use<<','<<mask<<','<<goal<<','<<head(r.answer)<<','<<old.stats.nodes<<','
                    <<fresh.stats.nodes-old.stats.nodes<<','<<s.stats.nodes<<','<<s.stats.exchanges<<'\n';
            }
        }
    }
}
