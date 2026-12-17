// Training only. Choose first delay at a non-root d>=2 node. Compare
// releasing its suffix after different amounts of work in exactly this node.
#include "secondrun.h"
using namespace e8;
struct Watch:NoEvents{
    int threshold=0,ply=-1,id=-1,lo=0,hi=0,first=-1,stop=0,cut=-1,bound=0,demand=-1;
    U at=0,spent=0,work=0,signal=0;
    int n=0,pending=0,count=0;
    Ranked* active=nullptr;
    void inspect(Search&,const Board&,int p,int d,int a,int b,Ranked* list,int length,int,int,U t){
        if(ply>=0||!p||d<2)return;
        int j=0;
        while(j<length&&list[j].score>=0)j++;
        if(j==length||!j||list[j-1].score>=4000000)return;
        ply=p;at=t;pending=j;n=length;active=list;lo=a;hi=b;
        id=key(list[j].m);first=key(list[0].m);
    }
    void after(int p,int k,int i,int v,U,U end,int){
        if(p!=ply||!active)return;
        count++;if(k==id)demand=i;
        if(v>=hi)cut=i;
        if(v>=hi||i+1>=pending||threshold<=0||stop)return;
        if(end-at-1>=U(threshold)){
            stop=1;spent=end-at-1;signal=i+1;
            std::rotate(active+i+1,active+pending,active+n);
        }
    }
    void finish(int p,int,int,int,int,int,U t,U end){
        if(p==ply&&active&&t==at){work=end-at;active=nullptr;}
    }
};
int main(){
    initialize();cout<<"game,threshold,value,root,n,at,ply,alpha,beta,len,first,delayed,initialRank,alarm,spent,afterChildren,children,seen,cut,subtree\n";
    for(auto&g:read("train")){
        Watch prior;int score=99999;
        for(int th:{0,1,8,64}){
            Watch w;w.threshold=th;
            auto r=run(g,4,1,0,false,w);
            verify(g,r);int k=head(r.a);
            if(!th){prior=w;score=r.a.value;}
            need(r.a.value==score&&prior.at==w.at&&prior.id==w.id&&prior.first==w.first&&prior.hi==w.hi&&prior.lo==w.lo,"fork");
            certificate(g,4,0,k,score);
            cout<<g.id<<','<<th<<','<<score<<','<<k<<','<<r.t.nodes<<','<<w.at<<','<<w.ply<<','<<w.lo<<','<<w.hi<<','<<w.n<<','<<w.first<<','<<w.id<<','<<w.pending<<','<<w.stop<<','<<w.spent<<','<<w.signal<<','<<w.count<<','<<w.demand<<','<<w.cut<<','<<w.work<<'\n';
        }
    }
}
