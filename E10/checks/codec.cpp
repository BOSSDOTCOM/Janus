#include "subject.h"
#include <fstream>
#include <iostream>
#include <random>
#include <sstream>
#include <set>
using namespace mem;
using namespace std;
using namespace core::rules;
void need(bool ok,const char*why){if(!ok)throw runtime_error(why);}
struct Trace{
    Board b;
    H keys[6]{};
    int p=0;
    void play(Move m){
        need(p<6,"length");keys[p++]=key(m);b=core::play(b,m);
    }
    Trace(Board root,const string& path):b(root){
        istringstream s(path);
        for(string x;s>>x;)play(parse_move(b,x));
    }
};
U compareCount=0,valid=0,checked=0,flags[4]{};
int testno=0,method;
template<int M>void compare(const Board& root,const Trace& a,const Trace& b,int d,int q,U tag){
    method=M;
    Record<M> x{};
    write<M>(x,a.b,a.keys,a.p,d,q,tag);
    need(remaining<M>(x)==d,"remaining");
    auto match=[&](int depth,U hash){
        return compatible<M>(x,root,b.b,b.keys,b.p,depth,q,hash)!=0;};
    int j=0;while(j<a.p&&j<b.p&&a.keys[j]==b.keys[j])++j;
    bool equal=j==a.p&&j==b.p;
    bool same=a.p==b.p&&a.b==b.b;
    const int limit=a.p+d+q;
    bool relaxed=(j+4>=limit)||(limit<=8&&root.rights!=a.b.rights);
    bool ex=equal||(same&&M!=3&&M!=8&&(a.b.half+d+q<8||(M==9&&relaxed)));
    bool z=match(d,tag);
    need(z==ex,"forced-signature test");
    need(!match(d==1?2:1,tag),"different depth");
    if constexpr(M==5||M==6||M==9)need(!match(d,tag^(U(1)<<63)),"changed filter");
    compareCount++;valid+=ex;
}
void test(const Board& root,const Trace& a,const Trace& b,int d,int q,U tag){
    ++testno;
    need(recover(root,a.keys,a.p)==a.b&&recover(root,b.keys,b.p)==b.b,"unpacked replay");
    auto all=[&]<int... I>(integer_sequence<int,I...>){(compare<I+1>(root,a,b,d,q,tag),...);};
    all(make_integer_sequence<int,24>{});
}
void pairTest(string fen,string x,string y,int d,int q,int expected, int relaxed){
    auto b=core::parse(fen);
    Trace a(b,x),c(b,y);
    test(b,a,c,d,q,0);
    for(int m:{1,9}){
        auto one=[&]<int M>(){
            Record<M> z{};
            write<M>(z,a.b,a.keys,a.p,d,q,0);
            return int(compatible<M>(z,b,c.b,c.keys,c.p,d,q,0));
        };
        need((m==1?one.operator()<1>():one.operator()<9>())==(m==1?expected:relaxed),"targeted permission");
    }
}
int main()try{
    initialize();
    for(int x=-32000;x<=32000;x++){
        need(down(x)==int(floor(x/16.0))*16&&up(x)==int(ceil(x/16.0))*16,"directed rounding");
    }
    set<unsigned> codes;
    for(int f=0;f<64;f++)for(int t=0;t<64;t++)for(int p=0;p<=4;p++){
        int x=abs(f%8-t%8),y=abs(f/8-t/8);
        bool ok=p?(y==1&&x<=1&&(f/8==1||f/8==6)&&(t/8==0||t/8==7)):
          (f!=t&&(!x||!y||x==y||x*y==2));
        if(!ok)continue;
        unsigned raw=f*512+t*8+p;
        unsigned packedKey=encode(raw);
        need(packedKey<8192&&codes.insert(packedKey).second,"injectivity");
        for(unsigned h=0;h<8;h++)need(decode(packedKey|(h<<13))==raw,"move unpacks");
    }
    need(codes.size()==1968,"domain");
    pairTest("3r3k/8/8/8/8/8/8/5K2 w - - 3 3","f1e1 d8a8 e1d1 a8d8","f1e2 d8a8 e2d1 a8d8",1,0,0,0);
    pairTest("4k1n1/8/8/8/8/8/8/R3K1N1 w Q - 10 8","a1a2 g8f6 g1f3","g1f3 g8f6 a1a2",2,1,0,2);
    pairTest("4k1n1/8/8/8/8/8/8/R3K1N1 w - - 10 8","g1f3 g8f6 f3g1 e8e7","g1f3 e8e7 f3g1 g8f6",1,0,0,2);
    pairTest("4k1n1/8/8/8/8/8/8/R3K1N1 w - - 0 8","g1f3 g8f6 f3g1 e8e7","g1f3 e8e7 f3g1 g8f6",1,1,2,2);
    pairTest("4k1n1/8/8/8/8/8/8/R3K1N1 w Q - 0 8","a1a2 g8f6 a2a1 f6g8","g1f3 g8f6 f3g1 f6g8",1,1,0,0);
    pairTest("4k1n1/8/8/8/8/8/P7/4K1N1 w - - 0 8","a2a4 g8f6 g1f3","g1f3 g8f6 a2a4",1,1,0,0);
    pairTest("4k1n1/8/8/8/8/8/P7/4K1N1 w - - 0 8","a2a3 g8f6 g1f3","g1f3 g8f6 a2a3",1,1,0,0);
    pairTest("4k1n1/8/8/8/8/8/8/R3K1N1 w Q - 0 8","g1f3 g8f6 f3g1 f6g8 g1f3","g1f3",1,1,0,0);
    std::ifstream rows("../../E7/data/reference.txt");string row;
    mt19937_64 random(93067);
    while(getline(rows,row)){
        istringstream s(row);string fen,path;
        getline(s,fen,'|');getline(s,path,'|');
        Board root=core::parse(fen);
        istringstream plies(path);
        for(string t;plies>>t;)root=core::play(root,parse_move(root,t));
        Move moves[256],next[256];int n=core::generate(root,moves);
        for(int i=0;i<n;i++){
            Trace a(root,""),b(root,"");a.play(moves[i]);b.play(moves[(i+1)%n]);
            flags[moves[i].special]++;flags[3]+=bool(moves[i].promo);
            for(int p=1;p<=6;p++){
                int d=1+random()%(7-p),q=random()%5;
                test(root,a,b,d,q,0);test(root,a,a,d,q,random());
                if(p==6)break;
                int na=core::generate(a.b,next);
                if(!na)break;
                a.play(next[random()%na]);
                int nb=core::generate(b.b,next);
                if(!nb)break;
                b.play(next[random()%nb]);
            }
            checked++;
        }
    }
    need(checked&&flags[1]&&flags[2]&&flags[3],"special coverage");
    cout<<"PASS domain "<<codes.size()<<" first edges "<<checked<<" ep "<<flags[1]<<" castles "<<flags[2]<<" promotions "<<flags[3]<<" signature pairs "<<testno<<" comparisons "<<compareCount<<" compatible "<<valid<<" rounding 64001\n";
}catch(exception&e){cout<<"REJECT pair "<<testno<<" method "<<method<<' '<<e.what()<<'\n';return 1;}
