// Second full legal walk, no SAN parser. Validate teacher line and export derived rows.
#include "terms.h"
#include <fstream>
#include <iostream>
#include <iomanip>
#include <sstream>
#include <stdexcept>
#include <algorithm>
using namespace std;
using namespace core;
struct Example {uint16_t piece[32];short cp,material;uint8_t count,side,kw,kb;short terms[16];};
static_assert(sizeof(Example)==104);
void check(bool ok){if(!ok)throw runtime_error("data integrity");}
template<class T>T read(ifstream& f){
    T t;check(bool(f.read((char*)&t,sizeof t)));return t;
}
int main(int argc,char** argv){
    check(argc>=4);
    janus::initialize();
    auto root=parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1");
    ifstream history(argv[1]),q(argv[2],ios::binary);
    string prefix=argv[3];
    ofstream data(prefix+".train",ios::binary),audit(prefix+".audit",ios::binary),meta(prefix+".meta",ios::binary);
    bool detailed=argc>4; // full audit outputs for development / diagnostics
    long long n=0,accepted=0,miss=0,mates=0,capture=0,moves=0,promos=0,checked=0;
    long long cnt[3][2]{},classes[3][3]{},pieces[33]{},totals[5]{};
    long long contradictory=0;
    string line;
    while(getline(history,line)){
        istringstream record(line);
        string g,role,month,a,b,indices;int elo,outcome;
        check(bool(record>>g>>role>>month>>a>>b>>elo>>outcome>>indices));
        replace(indices.begin(),indices.end(),',',' ');
        istringstream index(indices);
        int at;check(bool(index>>at));
        Board u=root;int ply=0;string m;
        while(record>>m){
            u=play(u,rules::parse_move(u,m));ply++;moves++;
            if(ply!=at)continue;
            int len=read<uint16_t>(q);
            int cp=read<int16_t>(q),mate=read<int>(q),depth=read<uint8_t>(q);
            unsigned nodes=read<uint32_t>(q);
            read<uint32_t>(q);
            int size=read<uint8_t>(q);check(size>0&&len==16+size*2);
            bool noisy=false,chk=core::in_check(u);
            Board pv=u;
            for(int j=0;j<size;j++){
                int k=read<uint16_t>(q);
                if(!depth&&!nodes){check(k==0);continue;}
                auto t=rules::legal_move(pv,k/512,k/8%64,k%8);
                if(!j){capture+=t.capture;promos+=t.promo!=0;noisy=t.capture||t.promo;}
                pv=play(pv,t);
            }
            check(!mate||cp==(mate>0?1:-1)*(10000-abs(mate)));
            check((depth>0&&nodes&&abs(cp)<30000)||(!depth&&cp==32767));
            n++;miss+=!depth;mates+=mate!=0;checked+=chk;
            bool keep=depth&&!chk&&!noisy&&!mate&&abs(cp)<=1500;
            int k=popcount(occ(u)),res=u.side?-outcome:outcome;
            pieces[k]++;cnt[k<=10?0:k<=22?1:2][u.side]++;
            if(depth){classes[(cp>80)-(cp<-80)+1][res+1]++;contradictory+=res*cp< -250;}
            if(keep||detailed){
                Example ex{};ex.cp=cp;
                ex.side=u.side;ex.kw=countr_zero(u.bb[0][5]);ex.kb=countr_zero(u.bb[1][5]);
                for(int c=0;c<2;c++)for(int j=0;j<6;j++)for(U v=u.bb[c][j];v;v&=v-1)
                    ex.piece[ex.count++]=(c*6+j)*64+countr_zero(v);
                auto h=conventional::features(u);
                ex.material=h[0];for(int j=0;j<16;j++)ex.terms[j]=h[j+1];
                if(keep){
                    data.write((char*)&ex,sizeof ex);
                    totals[0]+=u.side;totals[1]+=abs(ex.material)>=300;totals[2]+=k<=10;totals[3]+=k>=25;totals[4]+=res*cp< -250;
                    accepted++;
                }
                if(detailed){
                    audit.write((char*)&ex,sizeof ex);
                    meta.put(char(keep));meta.put(char(noisy));meta.put(char(chk));meta.put(char(res+1));
                }
            }
            if(!(index>>at))at=-1;
        }
        check(at==-1);
    }
    check(q.peek()==EOF&&n>0&&accepted>0);
    data.close();audit.close();meta.close();check(bool(data&&audit&&meta));
    cout<<"{\"n\":"<<n<<",\"moves\":"<<moves<<",\"accepted\":"<<accepted<<",\"missing\":"<<miss<<",\"mates\":"<<mates<<",\"captures\":"<<capture<<",\"checks\":"<<checked<<",\"promotions\":"<<promos<<",\"contrary\":"<<contradictory;
    auto show=[](string name,const long long* values,int n){
        cout<<",\""<<name<<"\":[";
        for(int j=0;j<n;j++)cout<<(j?",":"")<<values[j];
        cout<<"]";
    };
    show("occupancy",pieces,33);
    show("accepted_black_imbalance_end_open_contrary",totals,5);
    for(int i=0;i<3;i++){
        show("phase"+to_string(i),cnt[i],2);show("outcome"+to_string(i),classes[i],3);
    }
    cout<<"}"<<endl;
}
