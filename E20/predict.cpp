// Score a common blind view of all training and selection rows.
// Independent of the optimizer. Report both float and integer and transform range.
#include "net.h"
#include "linear.h"
#include <sstream>
#include <cmath>
#include <iomanip>
using namespace std;
using namespace neuro;
struct Input{unsigned short x[32];short cp,mat;unsigned char n,stm,w,b;short terms[16];};
static_assert(sizeof(Input)==104);
core::Board state(const Input& r){
    core::Board b;
    for(int j=0;j<r.n;j++){
        int x=r.x[j];
        b.bb[x/384][(x/64)%6]|=1ULL<<(x%64);
        b.colors[x/384]|=1ULL<<(x%64);
    }
    b.side=r.stm;
    return b;
}
struct Triplet{float value;int deployed,origin;};
struct Sample{
    vector<Input> data;
    vector<Triplet> z;
    double maxError=0,avgError=0;
    unsigned long long clipped=0;
    int peak=0;
    Sample(string file){
        ifstream f(file,ios::binary|ios::ate);
        require(f&&f.tellg()>0&&f.tellg()%104==0,"data");
        data.resize(f.tellg()/104);f.seekg(0);
        require(bool(f.read((char*)data.data(),104*data.size())),"fixture");z.reserve(data.size());
    }
    void add(const Input& a,int deployed,double v){
        maxError=max(maxError,abs(v-deployed));avgError+=abs(v-deployed);
        z.push_back({float(v),deployed,a.cp});
    }
    template<int W,int B> void run(string model,string path){
        auto p=make_unique<Net<W,B>>();p->load(model);
        vector<float> w((768*B+3)*W+1);
        ifstream f(path,ios::binary);require(bool(f.read((char*)w.data(),4*w.size()))&&f.peek()==EOF,"float");
        constexpr int start=768*B*W;
        for(auto& a:data){
            auto b=state(a);
            typename Net<W,B>::State s;
            p->refresh(b,s);int cp=p->score(s,b.side);
            require(a.mat==(b.side?-s.material:s.material),"material");
            double y=a.mat+200.*w.back();
            for(int c=0;c<2;c++){
                double sums[W];
                for(int j=0;j<W;j++)sums[j]=w[start+j];
                int bucket=p->bucket(b,c);
                for(int j=0;j<a.n;j++){
                    int id=a.x[j];if(c)id=(id/384? id-384:id+384)^56;
                    for(int u=0;u<W;u++)sums[u]+=w[(768*bucket+id)*W+u];
                }
                for(int i=0;i<W;i++){
                    peak=max(peak,abs(int(s.a[c][i])));
                    clipped+=sums[i]>=1;
                    double t=clamp(sums[i],0.,1.);
                    y+=200.*t*t*w[start+(1+(c^a.stm))*W+i];
                }
            }
            add(a,cp,y);
        }
    }
    template<int B,bool T> void lin(string model,string path){
        conventional::Linear<B,T> l;l.load(model);
        vector<double> w(17+l.count);
        ifstream f(path,ios::binary);require(bool(f.read((char*)w.data(),8*w.size()))&&f.peek()==EOF,"linear");
        const int anchor[]={2,6,5,18,2,28,29,-13,-10,7,26,-3,-16,-6,-3,-1};
        const double sd[]={1.5,5,6,16,4,24,24,18,18,5,22,7,16,12,4,8};
        for(auto& a:data){
            auto b=state(a);
            int cp=l.score(b);
            double y=a.mat+30*w[0];int q=a.mat*64+l.offset;
            if(T)for(int i=0;i<16;i++){
                y+=a.terms[i]*(anchor[i]+sd[i]*w[1+i]);
                q+=a.terms[i]*l.h[i];
            }
            if(B)for(int j=0;j<a.n;j++){
                int t=a.x[j];
                for(int c=0;c<2;c++){
                    int id=c?((t>=384?t-384:t+384)^56):t;
                    if(c==a.stm){y+=w[17+id]*9;q+=l.delta[id];}
                    if(B==4){
                        int k=id+768*(1+4*(c^a.stm)+Net<64,4>::bucket(b,c));
                        y+=w[17+k]*4.5;q+=l.delta[k];
                    }
                }
            }
            require((q+(q<0?-32:32))/64==cp,"linear score");
            add(a,cp,y);
        }
    }
};
int main(int argc,char** argv){
    janus::initialize();
    require(argc==7,"input model float arch region output");
    Sample a(argv[1]);
    int w=stoi(argv[4]),b=stoi(argv[5]);
    if(w==32&&b==1)a.run<32,1>(argv[2],argv[3]);
    else if(w==64&&b==1)a.run<64,1>(argv[2],argv[3]);
    else if(w==64&&b==4)a.run<64,4>(argv[2],argv[3]);
    else if(w==1&&b==1)a.lin<1,false>(argv[2],argv[3]);
    else if(w==1&&b==4)a.lin<4,false>(argv[2],argv[3]);
    else if(w==2&&b==1)a.lin<1,true>(argv[2],argv[3]);
    else if(w==2&&b==0)a.lin<0,true>(argv[2],argv[3]);
    else throw logic_error("unknown");
    ofstream f(argv[6],ios::binary);f.write((char*)a.z.data(),a.z.size()*sizeof(Triplet));
    cout<<setprecision(12)<<"{\"max\":"<<a.maxError<<",\"mae\":"<<a.avgError/a.z.size()<<",\"saturated\":"<<a.clipped<<",\"peak\":"<<a.peak<<"}\n";
}
