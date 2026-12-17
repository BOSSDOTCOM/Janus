#include "../run.h"
using namespace e8;
string moveName(int k){
    if(k<0)return "-";
    string s;
    for(int i:{k/512,k/8%64}){s+=char('a'+i%8);s+=char('1'+i/8);}
    if(k%8)s+=" nbrq"[k%8];
    return s;
}
struct Spot{
    U at=0,first=0,spent=0,local=0;
    int iter=0,p=0,pos=-1,from=0,k=0,g=0;
};
struct Record{
    U cost=0;
    int lo=0,hi=0,v=0;
};
struct Study:NoEvents{
    int target=0,iter=0,action=-1; // -1 discovery, 0 control, 1 promote, 2 whole order, 3 alternate
    vector<Spot> sites;
    Spot cur[10],wanted;
    int path[10]{},lo[10],hi[10];
    vector<Ranked> initial,real;
    map<int,Record> outcomes;
    string fen,prefix;
    int principal,hint,l,h;
    U local=0;bool hit=false;
    void inspect(Search&,const Board& b,int p,int d,int alpha,int beta,Ranked* a,int n,int pv,int tt,U at){
        if(!d)return;
        cur[p]=Spot{at,0,0,0,iter,p};
        if(action>=0 && at!=wanted.at)return;
        if(action<0){
            vector<Ranked> other(a,a+n);
            for(auto&x:other){
                auto m=x.m;
                if(x.score>=8000000||!(m.capture||m.promo))continue;
                if(target==0)x.score=4000000+16*(values[m.victim]+(m.promo?values[m.promo]:0))-values[m.piece];
                else if(x.score<0 && swap_score(b,m)>=-10)x.score+=5000000;
            }
            sort(other.begin(),other.end(),[](auto&x,auto&y){
                return x.score!=y.score?x.score>y.score:key(x.m)<key(y.m);
            });
            for(int i=0;i<n;i++)if(key(a[i].m)!=key(other[i].m)){
                auto& c=cur[p];c.pos=i;c.k=key(other[i].m);c.from=i;
                while(c.from<n&&key(a[c.from].m)!=c.k)c.from++;
                need(c.from<n,"key");c.g=swap_score(b,a[c.from].m);
                break;
            }
            return;
        }
        need(!hit&&iter==wanted.iter&&p==wanted.p,"occurrence");
        hit=true;l=alpha;h=beta;principal=pv;hint=tt;fen=core::fen(b);
        for(int j=0;j<p;j++)prefix+=moveName(path[j])+" ";
        initial.assign(a,a+n);
        int i=wanted.pos,j=wanted.from;
        if(action==4)rotate(a+i,a+j,a+j+1);
        if(action==1)rotate(a+i,a+j,a+j+1);
        if(action==2){
            for(int t=0;t<n;t++){
                auto m=a[t].m;
                if(a[t].score>=8000000||!(m.capture||m.promo))continue;
                if(!target)a[t].score=4000000+16*(values[m.victim]+(m.promo?values[m.promo]:0))-values[m.piece];
                else if(a[t].score<0&&swap_score(b,m)>=-10)a[t].score+=5000000;
            }
            sort(a,a+n,[](auto&x,auto&y){return x.score!=y.score?x.score>y.score:key(x.m)<key(y.m);});
        }
        if(action>0)need(key(a[i].m)==wanted.k,"target differs");
        real.assign(a,a+n);
    }
    void before(const Board&,int p,int,int alpha,int beta,int,int i,Move m,U start){
        lo[p]=alpha;hi[p]=beta;path[p]=key(m);
        if(i==cur[p].pos)cur[p].first=start;
    }
    void after(int p,int k,int,int v,U begin,U end,int){
        if(action>=0&&hit&&wanted.p==p&&!local)outcomes[k]={end-begin,lo[p],hi[p],v};
    }
    void finish(int p,int d,int,int,int,int,U at,U end){
        if(!d)return;
        auto c=cur[p];
        if(action<0&&at==c.at&&c.first){
            c.local=end-at;c.spent=end-c.first;sites.push_back(c);
        }
        if(action>=0&&at==wanted.at)local=end-at;
    }
};
U spent=0;
pair<U,int> trace(const Game&g,int mode,Study& o,int value){
    Search s(g.path,combined,1,0);s.mode=mode;
    Answer a;
    for(int j:{1,2,4}){o.iter=j;s.final=j==4;a=s.iteration(j,-infinity,infinity,o);}
    need(a.value==value,"root value");
    spent+=s.stats.nodes;need(spent<130000000,"budget");
    return {s.stats.nodes,head(a)};
}
int main(){
    initialize();
    auto all=read("train");
    auto old=read("../../E7/data/train");
    all.insert(all.end(),old.begin(),old.end());
    ofstream report("forensic/events.csv"),details("forensic/candidates.csv");
    report<<"game,target,value,hard,alternate,divergences,selection,iter,node,ply,path,fen,lo,hi,pv,tt,move,see,from,to,oldLocal,newLocal,oldCost,newCost,localSaved,totalSaved,laterSaved,oldKey,newKey,action\n";
    details<<"game,target,node,action,rank,move,key,piece,victim,promo,see,priority,lo,hi,returned,cost\n";
    string id;int mode,v;U base,other;
    while(cin>>id>>mode>>v>>base>>other){
        auto found=find_if(all.begin(),all.end(),[&](auto&x){return x.id==id;});
        need(found!=all.end(),"id");auto& g=*found;
        Study scan;scan.target=mode;auto orig=trace(g,1,scan,v);need(orig.first==base,"hard");
        auto& z=scan.sites;
        need(!z.empty(),"no divergence");
        auto first=*min_element(z.begin(),z.end(),[](auto x,auto y){return x.first<y.first;});
        vector<pair<Spot,string>> selected={{first,"first"}};
        sort(z.begin(),z.end(),[](auto x,auto y){return x.spent!=y.spent?x.spent>y.spent:x.at<y.at;});
        int seen[10]={};
        for(auto c:z)if(c.iter==4&&seen[c.p]++<2&&c.at!=first.at)selected.push_back({c,"large"});
        for(auto [c,reason]:selected){
            Study control;
            // Two additional single moves identified after the first pass.
            string highlight=(id=="3515f54124f4cec9"&&c.at==17128)?"d6h2":
                             (id=="16bf6df995b14fc2"&&mode==2&&c.at==6579)?"g5f6":"";
            for(int act=0;act<=4;act++){
                if(act==3&&reason!="first")continue;
                if(act==4){
                    if(highlight.empty())continue;
                    int j=0;
                    for(auto z:control.initial){if(moveName(key(z.m))==highlight)break;++j;}
                    need(j>0&&j<int(control.initial.size()),"highlight");
                    c.pos=0;c.from=j;c.k=key(control.initial[j].m);
                    c.g=swap_score(core::parse(control.fen),control.initial[j].m);
                }
                Study o;o.target=mode;o.wanted=c;o.action=act;
                auto [work,k]=trace(g,act==3?mode:1,o,v);
                need(o.hit&&o.local,"missing");
                if(!act){control=o;need(work==base&&o.local==c.local,"baseline");}
                if(act==3)need(work==other,"alternate");
                need(o.fen==control.fen&&o.prefix==control.prefix&&o.l==control.l&&o.h==control.h,"path");
                need(o.local==1+accumulate(o.outcomes.begin(),o.outcomes.end(),U(0),
                    [](U a,auto x){return a+x.second.cost;}),"child partition");
                auto diff=(long long)c.local-(long long)o.local;
                long long global=(long long)base-work;
                report<<id<<','<<mode<<','<<v<<','<<base<<','<<other<<','<<z.size()<<','<<reason<<','<<c.iter<<','<<c.at<<','<<c.p<<','<<o.prefix<<','<<o.fen<<','<<o.l<<','<<o.h<<','<<moveName(o.principal)<<','<<moveName(o.hint)<<','<<moveName(c.k)<<','<<c.g<<','<<c.from<<','<<c.pos<<','<<c.local<<','<<o.local<<','<<base<<','<<work<<','<<(long long)diff<<','<<global<<','<<(global-(long long)diff)<<','<<moveName(orig.second)<<','<<moveName(k)<<','<<act<<'\n';
                int i=0;
                for(auto r:o.real){
                    auto m=r.m;auto x=o.outcomes[key(m)];
                    details<<id<<','<<mode<<','<<c.at<<','<<act<<','<<i++<<','<<moveName(key(m))<<','<<key(m)<<','<<int(m.piece)<<','<<int(m.victim)<<','<<m.promo<<','<<((m.capture||m.promo)?to_string(swap_score(core::parse(o.fen),m)):"")<<','<<r.score<<',';
                    if(x.cost)details<<x.lo<<','<<x.hi<<','<<x.v<<','<<x.cost;
                    else details<<",,,";
                    details<<'\n';
                }
            }
        }
        cerr<<id<<" "<<mode<<" "<<z.size()<<" "<<spent<<"\n";
    }
}

