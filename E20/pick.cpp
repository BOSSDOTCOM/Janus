// Source selection. No engine search, analyst or weights.
#include "../engine/search.h"
#include <fstream>
#include <iostream>
#include <unordered_set>
#include <chrono>
#include <map>
#include <memory>
#include <algorithm>
#include <iomanip>
#include <array>
using namespace std;
using namespace core;
const string start="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
Board first;
void require(bool ok){if(!ok)throw logic_error("source invariant");}
U mix(U a){a=(a^(a>>30))*0xbf58476d1ce4e5b9ULL;a=(a^(a>>27))*0x94d049bb133111ebULL;return a^(a>>31);}
struct Ban{
    U mask,n=0;
    vector<U> keys;
    Ban(int bits):mask((1ULL<<bits)-1),keys(mask+1){}
    bool used(U v,bool insert=false){
        if(!v)v=1;
        U i=mix(v)&mask;
        while(keys[i]&&keys[i]!=v)i=(i+1)&mask;
        if(keys[i])return true;
        if(insert){keys[i]=v;n++;require(n*10<mask*8);}
        return false;
    }
};
struct Finger{
    U w[4]{};
    void edit(int c,int j,int s){
        U slot=(j*2+c)*64;
        w[0]^=mix(123+slot+s);
        w[1]^=mix(123+slot+(s^7));
        w[2]^=mix(123+(slot^64)+(s^56));
        w[3]^=mix(123+(slot^64)+(s^63));
    }
    void step(int c,Move m){
        edit(c,m.piece,m.from);
        edit(c,m.promo?m.promo:m.piece,m.to);
        if(m.capture)edit(1-c,m.victim,m.to^(m.special==1?8:0));
        if(m.special==2){edit(c,3,c*56+(m.to>m.from?7:0));edit(c,3,(m.from+m.to)/2);}
    }
    U key()const{return *min_element(w,w+4);}
    Finger(const Board& b){
        for(int c=0;c<2;c++)for(int j=0;j<6;j++)for(U u=b.bb[c][j];u;u&=u-1)edit(c,j,countr_zero(u));
    }
    Finger(string placement){
        int sq=56;
        for(char ch:placement){
            if(ch=='/')sq-=16;
            else if(isdigit(ch))sq+=ch-'0';
            else{
                int j=string("PNBRQKpnbrqk").find(ch);require(j<12&&j>=0);
                edit(j/6,j%6,sq++);
            }
        }
        require(sq==8);
    }
};
string uci(Move m){
    string s;
    for(int sq:{m.from,m.to})s+=char('a'+sq%8),s+=char('1'+sq/8);
    if(m.promo)s+=" nbrq"[m.promo];
    return s;
}
bool san(const Board& b,string_view s,Move& chosen){
    if(s.empty())return false;
    if(s.back()=='+'||s.back()=='#')s.remove_suffix(1);
    int to,piece,fi=-1,rank=-1,pr=0;
    bool cap=false;
    if(s=="O-O"||s=="O-O-O"){piece=5;to=(s.size()==3?6:2)+56*b.side;}
    else{
        if(s.length()>2&&s[s.size()-2]=='='){
            pr=int(string_view(" NBRQ").find(s.back()));s.remove_suffix(2);
        }
        if(s.size()<2)return false;
        to=s[s.size()-2]-'a'+8*(s.back()-'1');s.remove_suffix(2);
        piece=0;
        if(!s.empty()&&s.front()>='A'&&s.front()<='Z'){
            piece=int(string_view("PNBRQK").find(s.front()));s.remove_prefix(1);
        }
        for(char c:s){
            if(c=='x')cap=true;
            else if(isdigit(c))rank=c-'1';
            else fi=c-'a';
        }
    }
    Move buf[256];int n=generate(b,buf);int count=0;
    for(int i=0;i<n;i++){
        auto m=buf[i];
        if(m.to==to&&m.piece==piece&&m.capture==cap&&m.promo==pr&&(fi<0||m.from%8==fi)&&(rank<0||m.from/8==rank)){
            chosen=m;count++;
        }
    }
    return count==1;
}
struct Row{
    string gid,role,month,a,b;int elo,result;
    Board positions[481];
    Move path[481];
    U keys[481];
    int n;
    bool parse(istringstream& f){
        Finger sig(first);positions[0]=first;n=0;
        string text;
        while(f>>text){
            auto& pos=positions[n];
            Move m{};
            if(n>=480||!san(pos,text,m))return false;
            path[n]=m;
            sig.step(pos.side,m);
            positions[n+1]=play(pos,m);
            keys[++n]=sig.key();
        }
        return n>=24;
    }
};
int balance(const Board& b){
    int sum=0;
    for(int c:{0,1})for(int j=0;j<5;j++)sum+=(c?-1:1)*popcount(b.bb[c][j])*array{1,3,3,5,9}[j];
    return sum;
}
bool live(const Row& r,int p,int minmoves){
    auto& b=r.positions[p];
    if(b.half>=100||rules::insufficient(b))return false;
    // Full source games continue after the sample, verify claimable repetition separately.
    Move buf[256];
    if(generate(b,buf)<minmoves)return false;
    int seen=1;
    for(int j=p-2;j>=0&&j>=p-b.half;j-=2)if(r.keys[j]==r.keys[p]&&rules::same_position(b,r.positions[j])&&++seen==3)return false;
    return true;
}
using Count=map<string,long long>;
void write(ostream& out,const Row& r,string role,const vector<int>& idx){
    out<<r.gid<<' '<<role<<' '<<r.month<<' '<<r.a<<' '<<r.b<<' '<<r.elo<<' '<<r.result<<' ';
    for(int p:idx)out<<p<<',';
    for(int i=0;i<r.n;i++)out<<' '<<uci(r.path[i]);
    out<<'\n';
}
int main(int argc,char** argv){
    require(argc==6);
    janus::initialize();first=parse(start);
    int pilot=stoi(argv[2]),full=stoi(argv[3]);
    string dir=argv[4];
    Ban ban(26),targets(17);
    unordered_set<string> ids,oldpeople,held;
    map<string,ofstream> out;
    Count n,games,stats;
    string x;
    for(string file:{"ids","users","roots","paths"}){
        ifstream f("out/e20/"+file+".txt");require(bool(f));
        while(getline(f,x)){
            if(file=="ids")ids.insert(x);
            if(file=="users")oldpeople.insert(x);
            if(file=="roots")ban.used(Finger(x).key(),true);
            if(file=="paths"){
                Board b=first;Finger a(b);
                istringstream line(x);
                int i=0;string s;
                while(line>>s){
                    auto m=rules::parse_move(b,s);a.step(b.side,m);b=play(b,m);
                    if(++i>=10)ban.used(a.key(),true);
                }
            }
        }
        cerr<<file<<' '<<ban.n<<endl;
    }
    Count limits={{"test",200},{"rep",200},{"switch",5500},{"sel",8192},{"choice",320},{"qual",200},{"games",6000},{"pilot0",pilot},{"pilot1",pilot}};
    for(int j=0;j<24;j++)limits[(j<10?"f0":"f")+to_string(j)]=full;
    ifstream in(argv[1]);vector<string> sources;
    while(in>>x)sources.push_back(x);
    require(sources.size()>10);
    int block=stoi(argv[5]);require(block>0);
    for(int pass=0;pass<3;pass++){
        vector<ifstream> streams;
        for(auto& f:sources)streams.emplace_back("out/e20/pool/"+f);
        auto eligible=[&](const string& s){return s[0]=='f'?pass==2:s[0]=='p'?pass==1:pass==0;};
        int wave=0;
        for(;;){
            bool done=true,read=false;
            for(auto& [k,v]:limits)if(eligible(k)&&n[k]<v)done=false;
            if(done)break;
            wave++;
            for(auto& f:streams)for(int z=0;z<block&&getline(f,x);z++){
                read=true;
                if(x.size()<75||!eligible(x.substr(65,1)))continue;
                Row r;istringstream line(x);
                require(bool(line>>r.gid>>r.role>>r.month>>r.a>>r.b>>r.elo>>r.result));
                if(r.role=="diagnostic")r.role=r.month>="2022"?"test":"rep";
                int digit=stoi(r.gid.substr(16,4),nullptr,16);
                if(r.role=="val")r.role=digit%10==0?"choice":digit%10==1?"qual":"sel";
                const string& arm=r.role;
                require(limits.count(arm));
                if(n[arm]>=limits.at(arm))continue;
                if(ids.count(r.gid)){stats["id"]++;continue;}
                if(held.count(r.a)||held.count(r.b)){stats["heldUser"]++;continue;}
                if(!pass&&(oldpeople.count(r.a)||oldpeople.count(r.b))){stats["priorUser"]++;continue;}
                if(!r.parse(line)){stats["parse"]++;continue;}
                int d=stoi(r.gid.substr(20,4),nullptr,16);
                int p=arm=="games"||arm=="qual"?14+2*(d%6):14+(d%min(95,r.n-20));
                if(arm=="switch")p=14+d%min(46,r.n-20);
                vector<int> idx;
                if(pass==0){
                    if(ban.used(r.keys[p])){stats["seen"]++;continue;}
                    if(!live(r,p,arm=="sel"?1:8)||abs(balance(r.positions[p]))>((arm=="games"||arm=="qual")?2:9)){stats["shape"]++;continue;}
                    bool reject=false;
                    for(int j=10;j<=r.n;j++)if(targets.used(r.keys[j])||(j!=p&&r.keys[j]==r.keys[p]))reject=true;
                    if(reject){stats["otherHistory"]++;continue;}
                    for(int j=10;j<=r.n;j++)ban.used(r.keys[j],true);
                    targets.used(r.keys[p],true);
                    idx.push_back(p);held.insert(r.a);held.insert(r.b);
                }else{
                    bool reject=false;
                    for(int j=10;j<=r.n;j++)if(targets.used(r.keys[j]))reject=true;
                    if(reject){stats["heldOnPath"]++;continue;}
                    for(int j=14+d%5;j<r.n&&j<=160;j+=5){
                        if(ban.used(r.keys[j])||!live(r,j,1)){stats["skipped"]++;continue;}
                        ban.used(r.keys[j],true);idx.push_back(j);
                        if(n[arm]+(long long)idx.size()>=limits.at(arm))break;
                    }
                    if(idx.empty())continue;
                }
                ids.insert(r.gid);n[arm]+=idx.size();games[arm]++;
                if(games[arm]==1){out[arm].open(dir+"/"+arm+".txt",ios::binary);require(out[arm].good());}
                write(out[arm],r,arm,idx);
            }
            if(wave%10==0)cerr<<"pass "<<pass<<" wave "<<wave<<" states "<<ban.n<<endl;
            if(!read)break;
        }
        for(auto& [k,v]:limits)if(eligible(k)){
            out[k].close();require(!out[k].fail()||v==0);
            cerr<<k<<" games "<<games[k]<<" examples "<<n[k]<<"/"<<v<<endl;
            cout<<k<<' '<<games[k]<<' '<<n[k]<<' '<<v<<endl;
        }
    }
    for(auto& [k,v]:stats)cout<<"declined-"<<k<<' '<<v<<'\n';
}
