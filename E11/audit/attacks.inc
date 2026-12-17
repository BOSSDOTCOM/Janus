using namespace experiment;
using namespace std;
struct Way{
 Frame f[10]{};
 H tr[9]{};
 int n=0;
 Way(string fen,string seq){
  f[0].b=core::parse(fen);
  istringstream input(seq);
  for(string s;input>>s;){
   auto m=core::rules::parse_move(f[n].b,s);
   tr[n]=key(m);
   f[n+1].b=core::play(f[n].b,m);++n;
  }
 }
};
template<int M>void probe(const char* why,string fen,string x,string y,int d=1,int q=1,bool yes=false){
 Bank11<M> bank(1);Way a(fen,x),b(fen,y);
 auto& slot=bank.at(0);
 bank.put(slot,a.f,a.tr,a.n,d,q,0);
 if(bank.good(slot,b.f,b.tr,b.n,d,q,0)!=yes){cout<<"REJECT "<<why<<endl;exit(1);}
}
int main(int argc,char** argv){
 initialize();fault=stoi(argv[1]);
 for(int i=0;i<=255;i++){
  Bank11<17> g(8);
  if(!i)g.at(0).w[0]=456;
  if(i==255&&g.at(0).w[0]){cout<<"REJECT epoch"<<endl;return 1;}
 }
 const string begin=e8::initial;
 probe<4>("fingerprint",begin,"e2e4","d2d4");
 probe<5>("history","3r3k/8/8/8/8/8/8/5K2 w - - 3 3","f1e1 d8a8 e1d1 a8d8","f1e2 d8a8 e2d1 a8d8",1,0);
 probe<7>("mask",begin,"g1f3","b1c3");
 probe<7>("missing rook origin","4k3/8/8/8/8/8/4K3/R6R w - - 0 1","a1d1","h1d1");
 probe<7>("rights","4k1n1/8/8/8/8/8/8/R3K1N1 w Q - 0 8","a1a2 g8f6 a2a1 f6g8","g1f3 g8f6 f3g1 f6g8");
 probe<9>("middle target","1r2k3/8/8/8/8/4K3/7n/R6R w - - 0 1","a1b1 b8b1 h1h2","h1h2 b8b1 a1b1");
 probe<9>("clock",begin,"a2a3 g8f6 g1f3","g1f3 g8f6 a2a3");
 probe<4>("prefix",begin,"e2e3 g8f6 g1f3 b8c6","e2e3 b8c6 g1f3 g8f6",1,1,true);
 probe<15>("source clock",begin,"a2a3 g8f6 g1f3","g1f3 g8f6 a2a3",4,2);
 probe<15>("live EP","4k1n1/3p4/8/4P3/8/8/8/4K1N1 b - - 0 1","d7d5 g1f3 g8f6","g8f6 g1f3 d7d5");
 cout<<"PASS clean"<<endl;
}
