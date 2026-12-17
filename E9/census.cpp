#include "input.h"
#include <unordered_map>
#include <unordered_set>
using namespace e8;
ofstream probes;
struct Shadow:NoEvents{
    struct Interval {int l=-infinity,h=infinity;};
    unordered_map<string,Interval> all;
    unordered_set<string> boards;
    string keys[13],id;
    bool excluded[13]{},emit=false;
    int used=0,under=0,strong=0,cert=0,eligible=0;
    static void add(string& s,const Board& b){
        s.append((const char*)b.bb,sizeof(b.bb));
        for(int z:{b.side,b.ep+1,b.rights})s+=char(z);
    }
    void enter(const Search&s,int p,int d,int q,int a,int b){
        auto& z=keys[p];z.clear();const auto& board=s.path[p].b;
        add(z,board);boards.insert(z);
        for(int x:{p,d,q})z+=char(x);
        z.append((const char*)&board.half,sizeof(int));
        if(board.half+d+q>=8)
            for(int j=p-1;j>=0&&p-j<=board.half;j--)add(z,s.path[j].b);
        // The root's earlier game is common and p and half specify its required suffix.
        auto it=all.find(z);
        bool hit=false;
        if(it!=all.end()){
            auto slot=it->second;
            hit=slot.l>=b||slot.h<=a||slot.l==slot.h;
            used+=hit;
        }
        excluded[p]=p&&excluded[p-1];
        if(excluded[p])under++;
        else if(hit){eligible++;excluded[p]=true;}
    }
    void record(const Search&s,int p,int,int,int a,int b,int v,U){
        auto& r=all[keys[p]];
        if(v>a||s.certain[p])r.l=max(r.l,v);
        if(v<b||s.certain[p])r.h=min(r.h,v);
        need(r.l<=r.h,"contradiction");
        cert+=s.certain[p];strong+=v<a||v>b;
    }
    void query(const Search&s,int p,int d,int i,int k,int a,int b,int w,int v,bool exact,U start){
        if(!emit)return;
        probes<<id<<','<<start<<','<<s.path[p].hash<<','<<p<<','<<d<<','<<i<<','<<k<<','<<a<<','<<b<<','<<w<<',';
        for(int j=0;j<p;j++)probes<<s.trail[j]<<'.';
        probes<<','<<v<<','<<exact<<','<<(s.stats.nodes-start)<<','<<(v>a&&v<b)<<'\n';
    }
};
int main(int,char**argv){
    initialize();string folder=string(argv[1])+"/";
    ofstream counts(folder+"contexts.csv"),ablate(folder+"channels.csv");
    probes.open(folder+"labels.csv");
    counts<<"arm,game,d,method,n,boards,contexts,cuttable,frontier,descendants,certified,stronger\n";
    ablate<<"arm,game,block,pvs,score,key,n,q,again,outerRetry\n";
    probes<<"game,start,hash,ply,d,index,key,a,b,width,path,result,exact,cost,retry\n";
    for(string arm:{"oldtest","oldreplica","test","replica"}){
        bool old=arm.starts_with("old");int d=old?4:5,num=0;
        for(auto&g:read(arm)){
            int score=99999;
            if(old)for(int block:{0,1,2,3,4,8})for(int p:{0,1}){
                Search s(g.path);s.mode=15;s.search(1);s.search(2);s.policy=p;s.block=block;
                auto ans=s.search(4);if(score==99999)score=ans.value;
                need(score==ans.value,"feedback");
                ablate<<arm<<','<<g.id<<','<<block<<','<<p<<','<<score<<','<<ans.line.moves[0]<<','<<s.stats.nodes<<','<<s.stats.qnodes<<','<<s.extra.research<<','<<s.evidence.outerRetry<<'\n';
            }
            if(num<(old?24:16))for(int m:{0,1,7}){
                Search s(g.path);s.mode=15;s.policy=m;
                Shadow c;c.id=g.id;c.emit=m==1&&num<4;
                for(int j=1;j<=d-2;j++)s.iteration(j,-infinity,infinity,c);
                auto ans=s.iteration(d,-infinity,infinity,c);
                if(score==99999)score=ans.value;
                need(score==ans.value,"shadow");
                counts<<arm<<','<<g.id<<','<<d<<','<<m<<','<<s.stats.nodes<<','<<c.boards.size()<<','<<c.all.size()<<','<<c.used<<','<<c.eligible<<','<<c.under<<','<<c.cert<<','<<c.strong<<'\n';
            }
            num++;
            if(num==(old?192:16))break;
        }
    }
}
