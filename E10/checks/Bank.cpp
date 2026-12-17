// Direct caller contract probes. The last corruptions are deliberately *outside*
// the healthy-memory invariant. Demonstrate why it is an explicit requirement.
#include "store.h"
#include <iostream>
#include <random>
using namespace mem;
void reject(bool ok){if(!ok)throw std::runtime_error("failed implication");}
int tested=0;
template<int M>void check(){
    std::mt19937 draw(55);
    Board root=core::parse("k7/8/8/8/2p5/8/PP6/7K w - - 0 1");
    auto child=[&](int which,H* record){
        Board b=root;
        for(int i=0;i<3;i++){
            auto m=core::rules::parse_move(b,i==1?"a8b8":(which==i?"a2a4":"b2b4"));
            b=core::play(b,m);
            record[i]=key(m);
        }
        return b;
    };
    H l[6]{},r[6]{};
    Board b=child(0,l),wrong=child(2,r);
    reject(b.half==wrong.half&&b.ep!=wrong.ep&&b.colors[0]==wrong.colors[0]&&!core::rules::same_position(b,wrong));
    int v;
    for(int truth:{-30000,-29994,-514,-17,-16,-15,-1,0,1,15,16,17,514,29994,30000}){
        Bank<M> t(4);
        auto ask=[&](int a,bool matched){
            int bta=a+1+int(draw()%2);
            bool z=t.get(root,matched?b:wrong,matched?l:r,3,2,1,0,a,bta,999,v);
            if(z)reject(matched&&((v<=a&&truth<=v)||(v>=bta&&truth>=v)));
            tested++;
        };
        for(int x=0;x<6;x++){
            int off=x<2?0:draw()%10;
            int score=truth+(x&1?off:-off);
            int a=score-(x&1?0:1);
            t.put(root,b,l,3,2,1,0,a,a+1,score,false,1,101);
            for(int i=-20;i<=20;i++){
                ask(truth+i,true);
                ask(truth+i,false);
            }
        }
        t.put(root,b,l,3,2,1,0,-32000,32000,truth,true,1,101);
        // Supplying another proof with the same tag must not combine conflicting scores.
        t.put(root,wrong,r,3,2,1,0,-32000,32000,-truth,true,1,101);
        ask(truth,true);
    }
}
int main(){
    initialize();
    auto all=[]<int... I>(std::integer_sequence<int,I...>){(check<I>(),...);};
    all(std::make_integer_sequence<int,25>{});
    std::cout<<"PASS bank implication checks "<<tested<<"\n";
    Board root=core::parse("4k1n1/8/8/8/8/8/8/R3K1N1 w - - 0 1");
    auto edge=core::rules::parse_move(root,"g1f3"),other=core::rules::parse_move(root,"g1h3");
    H u[6]={H(key(edge))},w[6]={H(key(other))};
    auto b=core::play(root,edge),c=core::play(root,other);
    Bank<6> t(4);
    int v;
    t.put(root,b,u,1,2,1,0,-32000,32000,324,true,1,13);
    reject(!t.get(root,c,w,1,2,1,0,0,1,20,v));
    Record<6> fake=t.data[0];
    write<6>(fake,c,w,1,2,1,0);
    fake.lower=fake.upper=324;
    t.data[0]=fake;
    reject(t.get(root,c,w,1,2,1,0,0,1,20,v)&&v==324);
    std::cout<<"EXPECTED VULNERABILITY changed path and retained payload accepted 324. Corruption protection excluded.\n";
}
