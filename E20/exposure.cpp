// Audit only. Prefix of sourcecheck.cpp, through the four exact arrays and hash function.
#include "census.h"
#include <unordered_map>
#include <cstring>
using namespace std;
struct Hash {size_t operator()(const Bits& b)const{return digest(b);}};
struct Hit {
    int fit=-1, row=-1, board=-1, side=0;
};
struct Position {int j,b,side;bool first;};
struct Ex {uint16_t facts[32];int16_t cp,material;uint8_t n,c,k1,k2;int16_t terms[16];};
static_assert(sizeof(Ex)==104);
int main(int argc,char**argv){
    if(argc!=2)return 7;
    ios::sync_with_stdio(false);cin.tie(nullptr);
    unordered_map<Bits,Hit,Hash> seen;
    unordered_map<Bits,uint32_t,Hash> early;
    vector<Bits> keys,starts;
    vector<Position> pos;
    auto remember=[&](const Placement& p,int side,bool first){
        auto v=p.key();
        auto& h=seen[v];
        if(h.board<0){h.board=(int)keys.size();keys.push_back(v);}
        int j=int(find(p.x,p.x+4,v)-p.x);
        check(j<4,"orientation");
        pos.push_back({int(pos.size()),h.board,side,first});
    };
    string line;
    while(getline(cin,line)){
        if(line.empty())break;
        istringstream s(line);
        int n;check(bool(s>>n),"count");
        Placement p;string u;int j=0;
        while(s>>u){
            if(j==8){starts.push_back(p.key());early[starts.back()];}
            if(j>=n)remember(p,j%2,j==n);
            p.push(u,j%2);j++;
        }
    }
    int played=(int)pos.size();
    check(played==2100497&&starts.size()==19200,"coverage");
    while(getline(cin,line)){
        istringstream s(line);string fen,turn;
        check(bool(s>>fen>>turn),"fen row");
        remember(Placement(fen),turn=="b",false);
    }
    check(pos.size()==played+6836u,"union");
    // Exact equality in these maps. Hash collisions only change the bucket scan.
    int rows=0,histories=0;
    for(int f=0;f<24;f++){
        string dir=string(argv[1])+"/f"+(f<10?"0":"")+to_string(f)+"/";
        ifstream records(dir+"scored",ios::binary),history(dir+"history");
        check(history.good()&&records.good(),"missing input");
        while(getline(history,line)){
            // Each row is one complete game. Exactly eight header fields.
            size_t s=0;
            for(int i=0;i<8;i++){
                s=line.find(' ',s);
                check(s!=string::npos,"metadata");s++;
            }
            Placement b;
            for(int i=0;i<8;i++){
                size_t t=line.find(' ',s);
                check(t!=string::npos,"uci");
                b.push(string_view(line).substr(s,t-s),i%2);
                s=t+1;
            }
            auto k=early.find(b.key());
            if(k!=early.end())k->second|=uint32_t(1)<<f;
            histories++;
        }
        int row=0;Ex e;
        while(records.read(reinterpret_cast<char*>(&e),sizeof(e))){
            Placement p("8/8/8/8/8/8/8/8");
            check(e.n>=2&&e.n<=32&&e.c<=1,"size");
            for(int i=0;i<e.n;i++){
                int v=e.facts[i],s=v%64;
                check(v<768&&p.get(s)==0,"piece list");
                p.set(s,1+v/64%6+(v>=384?8:0));
            }
            auto it=seen.find(p.key());
            if(it!=seen.end()){
                auto& q=it->second;check(q.fit<0,"duplicate admission");
                q.fit=f;q.row=row;q.side=e.c;
            }
            ++row;
        }
        check(!records.gcount()&&records.eof()&&history.eof(),"missing data");
        rows+=row;
        cerr<<f<<" "<<rows<<" labels, "<<histories<<" histories"<<endl;
    }
    check(histories==2384921&&rows==16363984,"all learning");
    cout<<keys.size()<<' '<<early.size()<<'\n';
    for(auto const& k:starts)cout<<early.at(k)<<' ';
    cout<<'\n';
    for(const Position& p:pos){
        auto& q=seen.at(keys.at(p.b));
        if(q.fit>=0){
            check(!p.first,"opening in training!");
            cout<<p.j<<' '<<q.fit<<' '<<q.row<<' '<<p.b<<' '<<p.side<<' '<<q.side<<'\n';
        }
    }
    return 0;
}
