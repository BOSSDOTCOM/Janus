// Independent fixed-point certificate via the frozen Janus board, with no shared solver code.
#include "../engine/board.h"
#include <bit>
#include <iostream>
#include <fstream>
#include <vector>
#include <stdexcept>
#include <algorithm>
using namespace std;
using namespace core;
static void need(bool ok){
    if(!ok){
#ifdef REPORT_BAD_CERTIFICATE
        cerr<<"invalid mate certificate"<<endl;
        std::exit(14);
#else
        throw runtime_error("invalid mate certificate");
#endif
    }
}
static int at(const Board& b){
    int n=0,j=-1;
    for(int i=0;i<5;i++)if(b.bb[0][i]){n=1;j=i;}
    if(!n||j==1||j==2)return -1;
    int off=0;
    if(j==3)off=524288;
    if(j==4)off=1048576;
    return off+b.side*262144+4096*countr_zero(b.bb[0][j])+64*countr_zero(b.bb[0][5])+countr_zero(b.bb[1][5]);
}
int main(int argc,char**argv){
    need(argc==2);
    ifstream f(argv[1],ios::binary);
    vector<unsigned char> cert(1572864);
    need(bool(f.read((char*)cert.data(),cert.size()))&&f.peek()==EOF);
    core::init();
    int legal=0,edges=0,wins=0;
    for(int kind : {0,3,4})for(int side=0;side<2;side++){
        int land=0,mates=0,bound=0;
        for(int p=0;p<64;p++)for(int a=0;a<64;a++)for(int b=0;b<64;b++){
            Board x{};
            x.side=side;x.bb[0][kind]=1ULL<<p;x.bb[0][5]=1ULL<<a;x.bb[1][5]=1ULL<<b;
            x.colors[0]=x.bb[0][kind]|x.bb[0][5];x.colors[1]=x.bb[1][5];
            int key=at(x);
            Board y=x;y.side=1-side;
            bool ok=popcount(occ(x))==3&&(kind||!(x.bb[0][0]&0xff000000000000ffULL))&&!in_check(y);
            need((cert[key]!=255)==ok);
            if(!ok)continue;
            land++;legal++;
            Move ms[64];int n=generate(x,ms);edges+=n;
            int val=0;
            if(!n)val=in_check(x)?1:0;
            else{
                int top=0,low=200;bool canDraw=false;
                for(int i=0;i<n;i++){
                    Board z=play(x,ms[i]);
                    int child=at(z);
                    int w=child>=0?cert[child]:0;
                    need(w!=255);
                    top=max(top,w);if(w)low=min(low,w);
                    else canDraw=true;
                }
                if(!side)val=top?low+1:0;
                else val=canDraw?0:top+1;
            }
            need(val==cert[key]&&val<=99);
            if(val){bound=max(bound,val-1);mates++;wins++;}
        }
        cout<<kind<<" "<<side<<" "<<land<<" "<<mates<<" "<<bound<<"\n";
    }
    cout<<"verified "<<legal<<" "<<edges<<" "<<wins<<endl;
}
