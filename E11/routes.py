from pathlib import Path
s=Path('../E10/checks/codec.cpp').read_text()
s=s[s.index('#include <fstream>'):s.index('U compareCount')]
s+="""
using namespace experiment;
U pairs11,checks11;
void test(const Board& root,const Trace& a,const Trace& b,int d,int q,U h){
 pairs11++;
 bool eq=a.p==b.p&&equal(a.keys,a.keys+a.p,b.keys);
 bool ok=a.p==b.p&&a.b.half+d+q<8&&b.b.half+d+q<8;
 auto frames=[&](const Trace& z){
    array<Frame,7> f{};f[0].b=root;U k=core::occ(root);
    for(int i=0;i<z.p;i++){
      auto r=z.keys[i];
      auto m=legal_move(f[i].b,r>>9,(r>>3)&63,r&7);
      f[i+1].b=core::play(f[i].b,m);
      k=advance(k,root,f[i+1].b,m,f[i].b.side);
      need(k==retained(root,f[i+1].b),"mask");
    }
    return f;
 };
 auto x=frames(a),y=frames(b);
 auto run=[&]<int M>(){
   Board old=a.b;
   if constexpr(M==15||M==18||M==19||M==20)old.half=b.b.half;
   if constexpr(M==15||M==18||M==19||M==21)if(effective_ep(old)==effective_ep(b.b))old.ep=b.b.ep;
   bool expected=eq||(ok&&old==b.b);
   Bank11<M> bank(4);
   auto& r=bank.at(h);
   if constexpr(M==8)bank.kept[a.p]=retained(root,a.b);
   bank.put(r,x.data(),a.keys,a.p,d,q,h);
   if constexpr(M==8)bank.kept[b.p]=retained(root,b.b);
   need(bank.good(r,y.data(),b.keys,b.p,d,q,h)==expected,"signature");
   if(b.p<6)need(!bank.good(r,y.data(),b.keys,b.p,d==1?2:1,q,h),"depth");
   checks11++;
 };
 auto all=[&]<int... I>(integer_sequence<int,I...>){(run.operator()<I+1>(),...);};
 all(make_integer_sequence<int,21>{});
}
void routes(){
 auto pairTest=[](string fen,string x,string y,int d,int q,int,int){
   auto r=core::parse(fen);test(r,Trace(r,x),Trace(r,y),d,q,0);
 };
 pairTest(e8::initial,"g1f3 g8f6 b1c3","b1c3 g8f6 g1f3",1,1,0,0);
 pairTest(e8::initial,"a2a3 a7a6 b2b3 b7b6 c2c3 c7c6","a2a3 a7a6 b2b3 b7b6 c2c3 c7c6",1,1,0,0);
 U checked=0,flags[4]{};
"""
raw=Path('../E10/checks/codec.cpp').read_text()
s+=raw[raw.index('    pairTest("3r3'):raw.index('    cout<<"PASS')].replace('../../E7','../E7')+'}\n'
Path('../out/e11/routes.inc').write_text(s)
