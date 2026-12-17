// Derive complete example bytes without bitboards, Janus, or predictor/optimizer headers.
// Mailbox with file overflow sentinel. Positive White, negative Black. Native LE platform.
#include <fstream>
#include <iostream>
#include <string>
#include <sstream>
#include <array>
#include <algorithm>
#include <map>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <stdexcept>
using namespace std;
static void ensure(bool v){if(!v)throw runtime_error("alternate rows");}
static int expand(int square){return square+8*(square/8);}
static int square(string_view s){return s[0]-'a'+16*(s[1]-'1');}
static int fold(int x){return 8*(x/16)+x%16;}
static int rankOf(int pos,int side){return side==1?(pos>>4):7-(pos>>4);}
static int slot(int side){return int(side==-1);}
const int N[]={-33,-31,-18,-14,14,18,31,33};
const int offsets[]={-1,1,16,-16,-17,-15,15,17};
const int base[]={0,100,320,330,500,900,0};
const int price[]={1,2,6,5,18,2,28,29,-13,-10,7,26,-3,-16,-6,-3,-1};
struct Grid{
    int cell[128]{},king[2]{4,116},color=1;
    Grid(){
        int back[]={4,2,3,5,6,3,2,4};
        for(int f=0;f<8;f++){cell[f]=back[f];cell[112+f]=-back[f];cell[16+f]=1;cell[96+f]=-1;}
    }
    void apply(string_view u){
        int src=square(u),dst=square(u.substr(2)),men=cell[src];
        ensure(!((src|dst)&0x88)&&men*color>0&&cell[dst]*color<=0);
        if(abs(men)==6){
            king[slot(color)]=dst;
            if(abs(dst-src)==2){
                int r=(src&112)+(dst>src?7:0);ensure(cell[r]==4*color);
                cell[(src+dst)/2]=cell[r];cell[r]=0;
            }
        }else if(abs(men)==1){
            if(src%16!=dst%16&&cell[dst]==0){
                ensure(cell[dst-color*16]==-color);
                cell[dst-color*16]=0;
            }
            if(u.size()==5){
                int k=int(string_view("  nbrq").find(u[4]));ensure(k>=2&&k<=5);men=k*color;
            }
        }
        cell[dst]=men;cell[src]=0;color=-color;
    }
    bool attacked() const{
        int pos=king[slot(color)];
        for(int j:N)if(!((pos+j)&0x88)&&cell[pos+j]==-2*color)return true;
        for(int j:{-1,1}){
            int from=pos+16*color+j;
            if(!(from&0x88)&&cell[from]==-color)return true;
        }
        for(int i=0;i<8;i++){
            int v=offsets[i],s=pos+v;
            for(;!(s&0x88);s+=v)if(cell[s]){
                if(cell[s]==-color*(i<4?4:3)||cell[s]==-color*5)return true;
                break;
            }
        }
        return false;
    }
    bool noisy(unsigned first)const{
        int from=expand(first/512),to=expand(first/8%64);
        ensure(first<32768&&cell[from]*color>0);
        return (first&7)||cell[to]||(abs(cell[from])==1&&from%16!=to%16);
    }
    array<int,17> facts(int c) const{
        int own=slot(c),other=1-own,k=king[own],zone=king[other],kf=clamp(k%16,1,6);
        array<int,17> v{};
        bool on[8]={};int threat[8];fill_n(threat,8,-1);
        int bishops=0;
        for(int h=0;h<64;h++){
            int s=expand(h),f=s%16,u=cell[s];
            if(u==c){if(on[f])v[8]++;on[f]=true;}
            if(u==-c)threat[f]=max(threat[f],rankOf(s,c));
            bishops+=u==3*c;
        }
        v[6]=bishops>1;
        v[13]=(k%16==3||k%16==4)+(rankOf(k,c)>0);v[14]=3;
        for(int h=0;h<64;h++){
            int s=expand(h),f=s%16,r=rankOf(s,c),u=cell[s]*c;
            if(u<=0)continue;
            v[0]+=base[u];
            if(u==1){
                v[2]+=r;if(f==0||f==7)v[12]+=r-1;
                if(abs(f-kf)<=1&&r-rankOf(k,c)==1)v[14]--;
                v[7]+=(f==3||f==4)&&r>=2&&r<=4;
                bool support=false,blocked=false;
                for(int g=max(0,f-1);g<=min(7,f+1);g++){
                    if(on[g]&&g!=f)support=true;
                    if(threat[g]>r)blocked=true;
                }
                v[9]+=!support;
                if(!blocked)v[10]+=(r-1)*(r-1);
                continue;
            }
            if(u==2||u==3){v[3]+=min(f,7-f)+min(r,7-r);v[4]+=r>0;}
            if(u==4)v[11]+=!on[f];
            bool access=false;
            auto near=[&](int a){return a!=zone&&abs(a%16-zone%16)<=1&&abs(a/16-zone/16)<=1;};
            if(u==2){
                for(int step:N){
                    int a=s+step;
                    if(a&0x88)continue;
                    v[5]+=cell[a]*c<=0;access|=near(a);
                }
            }else{
                for(int j=u==3?4:0;j<(u==4?4:8);j++){
                    int step=offsets[j];
                    for(int a=s+step;!(a&0x88);a+=step){
                        v[u==6?15:1]++;access|=near(a);
                        if(cell[a])break;
                    }
                }
            }
            if(access&&u!=6)v[16]--;
        }
        return v;
    }
    int emit(int y,ofstream& f,array<int,768>& counts)const{
        uint16_t raw[52]{};int n=0;
        for(int j=0;j<64;j++){
            int t=cell[expand(j)];
            if(!t)continue;
            ensure(n<32);
            int id=64*(abs(t)-1+6*int(t<0))+j;
            raw[n++]=uint16_t(id);
            counts[id]++;
        }
        sort(raw,raw+n);
        auto a=facts(color),b=facts(-color);
        raw[32]=uint16_t(y);raw[33]=uint16_t(a[0]-b[0]);
        raw[34]=uint16_t(n+256*slot(color));raw[35]=uint16_t(fold(king[0])+256*fold(king[1]));
        int cp=0;
        for(int i=0;i<17;i++){cp+=(a[i]-b[i])*price[i];if(i)raw[35+i]=uint16_t(a[i]-b[i]);}
        f.write((char*)raw,sizeof raw);
        return cp;
    }
};
int main(int argc,char **argv){
    if(argc!=5)return 1;
    ifstream a(argv[1]),labels(argv[2],ios::binary);
    ofstream f(argv[3],ios::binary),index(argv[4],ios::binary);
    ensure(a.good()&&labels.good());
    int total=0,good=0,n=0,checked=0,noise=0;long long spent=0;
    long long disagree=0;
    array<int,768> counts{};
    string line;
    while(getline(a,line)){
        istringstream in(line);string s;
        for(int t=0;t<8;t++)ensure(bool(in>>s));
        replace(s.begin(),s.end(),',',' ');
        istringstream which(s);int ply=0,target;ensure(bool(which>>target));
        Grid b;
        n++;
        while(in>>s){
            b.apply(s);ply++;
            if(ply!=target)continue;
            unsigned char row[1024];
            ensure(bool(labels.read((char*)row,2)));
            auto u16=[&](int j){return int(row[j])+int(row[j+1])*256;};
            auto u32=[&](int j){return unsigned(u16(j))+unsigned(u16(j+2))*65536u;};
            int num=u16(0);
            ensure(num>=18&&num<=1016&&bool(labels.read((char*)row+2,num)));
            ensure(16+2*row[17]==num);
            int cp=u16(2);if(cp>=32768)cp-=65536;
            bool mate=u32(4)!=0,answered=row[8]!=0;
            spent+=u32(13);
            auto shot=u16(18);
            bool check=b.attacked(),tactic=(answered||u32(9))&&b.noisy(shot);
            ensure(answered==(cp!=32767));
            noise+=tactic;checked+=check;
            if(answered&&!mate&&abs(cp)<=1500&&!check&&!tactic){
                index.write((char*)&total,sizeof total);
                int h=b.emit(cp,f,counts);
                disagree+=(h>0&&cp<0)||(h<0&&cp>0);
                good++;
            }
            total++;
            if(!(which>>target))target=-1;
        }
        ensure(target==-1);
    }
    f.close();index.close();
    ensure(labels.peek()==EOF&&total&&bool(f)&&bool(index));
    cout<<"{\"games\":"<<n<<",\"queries\":"<<total<<",\"paid\":"<<spent<<",\"eligible\":"<<good<<",\"checked\":"<<checked<<",\"tactical\":"<<noise<<",\"opposite\":"<<disagree<<",\"frequency\":[";
    for(int i=0;i<768;i++)cout<<(i?",":"")<<counts[i];
    cout<<"]}\n";
}
