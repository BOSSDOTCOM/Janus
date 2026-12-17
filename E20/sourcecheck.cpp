// Independent identity census. No Janus headers, hashes, chess or selection code.
#include <array>
#include <algorithm>
#include <numeric>
#include <cstdint>
#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>
#include <set>
#include <stdexcept>
#include <charconv>
using namespace std;
using U=uint64_t;
void check(bool v,string_view msg){if(!v)throw runtime_error(string(msg));}
U num(string_view s){U u;auto q=from_chars(s.data(),s.data()+s.size(),u,16);
    check(q.ec==errc{}&&q.ptr==s.data()+s.size(),"key");return u;}
using Bits=array<U,4>;
struct Placement{
    // Low nibble at a1. The four versions are always exact arrays.
    Bits x[4]{};
    int get(int i){return (x[0][i>>4]>>(4*(i%16)))&15;}
    void set(int i,int piece){
        for(int a=0;a<4;a++){
            int s=i^((a%2)*7)^((a/2)*56);
            U v=(!piece||a<2)?piece:(piece^8);
            int r=4*(s%16);auto& p=x[a][s/16];
            p=(p&~(15ULL<<r))|(v<<r);
        }
    }
    Placement(string_view fen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR"){
        int k=0;
        for(char c:fen){
            if(c=='/')continue;
            if(c>='1'&&c<='8'){k+=c-'0';continue;}
            auto i=string_view(".PNBRQK..pnbrqk").find(c);
            check(i<=14&&k<64,"fen");set((k++)^56,int(i));
        }
        check(k==64,"position");
    }
    void push(string_view s,int side){
        check(s.size()==4||s.size()==5,"len");
        auto sq=[&](int j){int i=s[j]-'a'+8*(s[j+1]-'1');check(unsigned(i)<64,"sq");return i;};
        int a=sq(0),b=sq(2),m=get(a),victim=get(b);
        check(m&&m/8==side&&(!victim||victim/8!=side),"side");
        if(m%8==1&&!victim&&a%8!=b%8){
            check(get(b^8)==1+(1-side)*8,"ep");set(b^8,0);
        }
        if(m%8==6&&abs(b-a)==2){
            int rook=(a&56)+(b>a?7:0);check(get(rook)==4+side*8,"O-O");
            set(rook,0);set((a+b)/2,4+side*8);
        }
        if(s.size()==5){
            int type=int(string_view("..nbrq").find(s[4]));
            check(type>=2&&type<=5&&m%8==1,"promotion");m=type+side*8;
        }
        set(a,0);set(b,m);
    }
    Bits key()const{return *min_element(x,x+4);}
};
U digest(const Bits& p){
    U v=0xf34b9abc73414315ULL;
    for(U a:p){
        v+=a;v=(v^(v>>33))*0xff51afd7ed558ccdULL;
        v=(v^(v>>33))*0xc4ceb9fe1a85ec53ULL;
        v^=v>>33;
    }
    return v?v:1;
}
struct Table{
    // Identity equality always produces equal keys. An alias would trigger investigation.
    static constexpr unsigned n=1u<<26;
    vector<U> key;
    vector<unsigned char> tag;
    unsigned filled=0;
    Table():key(n),tag(n){}
    unsigned char& at(U k){
        unsigned i=k&(n-1);
        while(key[i]&&key[i]!=k)i=(i+1)&(n-1);
        if(!key[i]){key[i]=k;filled++;check(filled<53000000,"capacity");}
        return tag[i];
    }
    unsigned char get(U k)const{
        unsigned i=k&(n-1);
        while(key[i]&&key[i]!=k)i=(i+1)&(n-1);
        return tag[i];
    }
};
// Distinguish one-ply and two-ply overlap from test or training query reuse.
struct Person{U lo;uint32_t hi;int role;auto operator<=>(const Person&)const=default;};
using Counts=map<string,long long>;
int main(int argc,char** argv){
    if(argc!=2)return 7;
    ios::sync_with_stdio(false);cin.tie(nullptr);
    Table ban;string s;
    vector<Bits> gameids;gameids.reserve(3000000);
    vector<Person> people;people.reserve(5700000);
    auto person=[&](const string& a,int role){
        check(a.size()==24,"id24");people.push_back({num(a.substr(0,16)),uint32_t(num(a.substr(16))),role});
    };
    auto game=[&](const string& a){
        Bits id;check(a.size()==64,"id64");
        for(int j=0;j<4;j++)id[j]=num(a.substr(16*j,16));
        gameids.push_back(id);return id;
    };
    for(string f:{"ids","users","roots","paths"}){
        ifstream in(string(argv[1])+"/"+f+".txt");check(in.good(),"legacy");
        while(getline(in,s)){
            if(f=="ids")game(s);
            else if(f=="users")person(s,0);
            else if(f=="roots")ban.at(digest(Placement(s).key()))=1;
            else{
                istringstream row(s);Placement b;int i=0;string u;
                while(row>>u){
                    b.push(u,i++%2);
                    if(i>=10)ban.at(digest(b.key()))=1;
                }
            }
        }
    }
    vector<string> names={"old"};
    map<int,Counts> summary;
    map<int,map<string,int>> family;
    map<int,map<string,int>> months;
    map<int,map<string,int>> before;
    string role;
    int n=0;
    Counts totals;
    totals["prior placements"]=ban.filled;
    while(getline(cin,s)){
        if(s.starts_with('@')){
            role=s.substr(1);n++;
            names.push_back(role);cerr<<role<<" "<<ban.filled<<endl;
            continue;
        }
        istringstream input(s);
        string gid,arm,month,w,b,idx,move;
        int elo,r;
        check(bool(input>>gid>>arm>>month>>w>>b>>elo>>r>>idx),"input");
        check(role==arm&&w!=b&&elo>=1550&&abs(r)<=1,"data");
        game(gid);person(w,n);person(b,n);
        int rolecode=num(gid.substr(0,8))%1000;
        int split=num(gid.substr(16,4))%10;
        bool teach=rolecode>=75;
        string expected=rolecode<25?(split==0?"choice":split==1?"qual":"sel"):rolecode<45?"games":rolecode<65?(month>="2022"?"test":"rep"):rolecode<75?"switch":rolecode<155?(rolecode%2?"pilot1":"pilot0"):"f";
        if(expected=="f"){int k=num(gid.substr(8,8))%24;expected+=string(k<10?"0":"")+to_string(k);}
        check(expected==role,"source side");
        replace(idx.begin(),idx.end(),',',' ');
        istringstream asks(idx);int p;check(bool(asks>>p),"empty");int f=p;
        Counts& q=summary[n];q["games"]++;q["ratings"]+=elo;q[r>0?"white":r<0?"black":"draw"]++;
        months[n][month]++;
        Placement pos;int i=0;
        string label;
        while(input>>move){
            pos.push(move,i++%2);
            if(i==1)label=move;
            if(i==2)family[n][label+" "+move]++;
            if(i==8)before[n][to_string(digest(pos.key()))]++;
            if(i<10)continue;
            U k=digest(pos.key());
            if(p==i){
                check(i>=14,"start");
                auto& name=ban.at(k);
                if(name){cerr<<"duplicate: "<<role<<" "<<i<<" "<<int(name)<<endl;check(false,"target leakage");}
                name=teach?4:3;
                q["questions"]++;q["black at query"]+=i%2;q["sumPly"]+=i;
                if(!(asks>>p))p=-1;
            }else if(teach){
                auto tag=ban.get(k);check(tag!=3,"held position on training path");
                q["old on suffix"]+=tag==1;
                q["held interior on suffix"]+=tag==2;
                q["other training target on suffix"]+=tag==4;
            }else{
                auto& tag=ban.at(k);
                check(tag!=3,"another held query on held path");
                if(!tag)tag=2;
            }
        }
        check(p==-1&&i>=24&&i<=480,"history");
        if(arm=="games")check(f%2==0&&f<=24&&i>=f+6,"start policy");
        q["short tail"]+=i<f+6;
    }
    sort(gameids.begin(),gameids.end());
    check(adjacent_find(gameids.begin(),gameids.end())==gameids.end(),"game reuse");
    sort(people.begin(),people.end());
    for(size_t j=0;j<people.size();){
        size_t end=j;
        U seen=0;
        int fits=0;bool held=false,old=false;
        while(end<people.size()&&people[end].lo==people[j].lo&&people[end].hi==people[j].hi){
            int r=people[end].role;end++;
            if(!r)old=true;
            else if(names[r][0]!='f'&&names[r].substr(0,5)!="pilot")held=true;
            if((seen>>r)&1)continue;
            if(r&&old)summary[r]["shared previous users"]++;
            if(r&&names[r][0]=='f')fits++;
            seen|=U(1)<<r;
            summary[r]["distinct users"]++;
        }
        check(!held||end==j+1,"participant leak");
        totals["participants appearing in multiple fits"]+=fits>=2;
        totals["people fit"]+=fits>0;
        totals["participants spanning development training and fit"]+=fits>0&&((seen>>8)&3u)!=0;
        j=end;
    }
    totals["identifiers incl old"]=gameids.size();
    totals["placements incl exclusions"]=ban.filled;
    set<string>train8;
    for(int i=1;i<=n;i++)if(names[i][0]=='f')for(auto& q:before[i])train8.insert(q.first);
    for(int i=1;i<=n;i++){
        auto& q=summary[i];q["families"]=family[i].size();q["ply8"]=before[i].size();
        for(auto& [u,count]:before[i])q["shared ply8 with fit"]+=train8.count(u)*count;
        for(auto& [name,v]:q)cout<<names[i]<<"\t"<<name<<"\t"<<v<<'\n';
        for(auto& [name,v]:family[i])cout<<names[i]<<"\tfamily "<<name<<"\t"<<v<<'\n';
        for(auto& [name,v]:months[i])cout<<names[i]<<"\tmonth "<<name<<"\t"<<v<<'\n';
    }
    for(auto& [key,v]:totals)cout<<"summary\t"<<key<<"\t"<<v<<'\n';
}
