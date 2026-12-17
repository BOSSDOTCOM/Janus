// CPU only. Bias-corrected dense Adam on sparse examples, fixed reduction order.
// Compile without fast-math or contraction. No evaluator headers.
#include <vector>
#include <algorithm>
#include <stdexcept>
#include <string>
#include <iomanip>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <fstream>
#include <chrono>
#include <numeric>
using namespace std;
struct Example {
    uint16_t square[32];
    short label,mat;
    uint8_t count,stm,kw,kb;
    short terms[16];
};
static_assert(sizeof(Example)==104);
using Timer=chrono::steady_clock;
using Floats=vector<float>;
auto zero=Timer::now();
double seconds(){return chrono::duration<double>(Timer::now()-zero).count();}
void ensure(bool ok){if(!ok)throw runtime_error("training contract");}
struct Rand{
    uint64_t s;
    unsigned next(){s^=s<<13;s^=s>>7;s^=s<<17;return unsigned(s>>32);}
    float normal(float radius){return (float(next()>>8)*(1.f/8388608)-1.f)*radius;}
};
inline float squish(float u){return 1.f/(1.f+expf(-u));}
struct Rates{long long lo=0,hi=0,n=0;};
constexpr int base=768;
inline int quadrant(int k){return k>=16?3:(k%8<=2?0:k%8<=4?1:2);}
inline int rotate(int id){return (id>=384?id-384:id+384)^56;}
struct Adam{
    Floats w,g,m,v;
    int step=0;
    Adam(int n):w(n),g(n),m(n),v(n){}
    double apply(int start,int end,float alpha,float decay,float cap){
        // g is already scaled by the batch size.
        float rate=alpha*sqrtf(1-powf(.999f,step))/(1-powf(.9f,step));
        double norm=0;
        for(int i=start;i<end;i++){
            float d=g[i];
            m[i]=.9f*m[i]+.1f*d;
            v[i]=.999f*v[i]+.001f*d*d;
            w[i]=clamp(w[i]*(1-alpha*decay)-rate*m[i]/(sqrtf(v[i])+1.e-8f*sqrtf(1-powf(.999f,step))),-cap,cap);
            norm+=double(d)*d;
            g[i]=0;
        }
        return norm;
    }
};
template<int W,int B>struct Model:Adam{
    static constexpr int planes=B==1?1:B+1;
    static constexpr int bias=base*planes*W,head=bias+W,t0=head+2*W;
    static constexpr float part=B==1?0:.5f;
    Model(Rand& rng):Adam(t0+1){
        for(int j=0;j<base*W;j++)w[j]=rng.normal(.047f);
        for(int j=bias;j<head;j++)w[j]=.24f+rng.normal(.06f);
        for(int j=head;j<t0;j++)w[j]=rng.normal(.11f);
    }
    float one(const Example& a,float trainScale,Rates* stat=nullptr){
        float acc[2][W];
        int id[2][32], extra[2];
        float y=a.mat/200.f+w[t0];
        for(int p=0;p<2;p++){
            int h=head+(p^a.stm)*W;
            extra[p]=(quadrant(p?(a.kb^56):a.kw)+1)*base*W;
            for(int i=0;i<W;i++)acc[p][i]=w[bias+i];
            for(int j=0;j<a.count;j++){
                int off=id[p][j]=W*(p?rotate(a.square[j]):a.square[j]);
                for(int i=0;i<W;i++){
                    float r=w[off+i];
                    if constexpr(B>1)r+=part*w[extra[p]+off+i];
                    acc[p][i]+=r;
                }
            }
            float y0=0;
            for(int i=0;i<W;i++){
                float v=acc[p][i];
                float t=clamp(v,0.f,1.f);
                if(stat){stat->lo+=v<=0;stat->hi+=v>=1;stat->n++;}
                y0+=(t*t)*w[h+i];
            }
            y+=y0;
        }
        if(trainScale!=0){
            float s=squish(y);
            float dy=trainScale*2.f*(s-squish(a.label/200.f))*s*(1.f-s);
            g[t0]+=dy;
            for(int p=0;p<2;p++){
                int h=head+(p^a.stm)*W;
                float delta[W];
                for(int i=0;i<W;i++){
                    float v=acc[p][i];
                    float t=clamp(v,0.f,1.f);
                    g[h+i]+=dy*t*t;
                    delta[i]=v>0&&v<1?dy*2.f*v*w[h+i]:0;
                    g[bias+i]+=delta[i];
                }
                for(int j=0;j<a.count;j++){
                    int off=id[p][j];
                    for(int i=0;i<W;i++){
                        g[off+i]+=delta[i];
                        if constexpr(B>1)g[extra[p]+off+i]+=part*delta[i];
                    }
                }
            }
        }
        return y;
    }
    double update(float lr,float decay){
        step++;
        double d=apply(0,bias,lr,decay,B==1?.75f:.5f);
        d+=apply(bias,head,lr,0,1.f);
        d+=apply(head,t0,lr*3,decay,1.275f);
        return d+apply(t0,t0+1,lr*3,0,5.f);
    }
    void save(const string& prefix)const{
        ofstream f(prefix+".raw",ios::binary),raw(prefix+".float",ios::binary);
        int hdr[]={0x30324e4a,1,W,B,base,1,1024,8,8192,26000,1,int(round(w[t0]*1600.f))};
        f.write((char*)hdr,sizeof hdr);
        auto store=[&](float x,int scale,int lim){
            short j=short(round(x*scale));ensure(abs(j)<=lim);
            f.write((char*)&j,2);
            raw.write((char*)&x,4);
        };
        for(int j=0;j<B*base*W;j++){
            float val=w[j%(base*W)];
            if constexpr(B>1)val+=part*w[j+base*W];
            store(val,1024,768);
        }
        for(int j=bias;j<head;j++)store(w[j],1024,1024);
        for(int j=head;j<t0;j++)store(w[j],1600,2040);
        raw.write((char*)&w[t0],4);
        f.close();raw.close();ensure(bool(f)&&bool(raw));
    }
};
vector<Example> dataset(string file,int limit){
    ifstream f(file,ios::binary|ios::ate);ensure(f&&f.tellg()>0&&size_t(f.tellg())%sizeof(Example)==0);
    size_t n=f.tellg()/sizeof(Example);
    if(limit){ensure(n>=size_t(limit));n=limit;}
    vector<Example> q(n);f.seekg(0);
    ensure(bool(f.read((char*)q.data(),n*sizeof(Example))));
    for(auto& r:q){
        ensure(r.count<=32&&r.count>=2&&r.stm<2&&r.kw<64&&r.kb<64);
        for(int j=0;j<r.count;j++)ensure(r.square[j]<768);
    }
    return q;
}
template<int W,int B>void train(char** v,int argc){
    auto data=dataset(v[1],stoi(v[6])),test=dataset(v[2],0);
    Rand rng{stoull(v[3])};ensure(rng.s);
    Model<W,B> model(rng);
    int epochs=stoi(v[7]),batch=stoi(v[8]),begin=0;
    float peak=stof(v[9]),decay=stof(v[10]);
    string out=v[11];
    vector<int> order(data.size());
    auto transfer=[&](auto call){
        call(&rng,sizeof rng);call(&model.step,sizeof(int));
        for(auto f:{&model.w,&model.m,&model.v})call(f->data(),f->size()*4);
    };
    if(argc>=13){
        begin=stoi(v[12]);
        if(begin){
            ifstream f(out+".e"+to_string(begin),ios::binary);
            transfer([&](void* p,size_t n){ensure(bool(f.read((char*)p,n)));});
        }
    }
    int end=argc>=14?stoi(v[13]):epochs;
    int chunk=(int(data.size())+batch-1)/batch;
    ensure(model.step==begin*chunk&&begin<end&&end<=epochs);
    if(argc>=15&&string(v[14])=="grad"){
        ofstream f(out+".grad",ios::binary);
        for(auto& a:data)model.one(a,1.f/data.size());
        for(auto r:{&model.w,&model.g})f.write((char*)r->data(),4*r->size());
        return;
    }
    cout<<setprecision(10);
    for(int e=begin;e<end;e++){
        double grad=0,loss=0;
        iota(order.begin(),order.end(),0);
        for(unsigned i=order.size();i>1;i--)swap(order[i-1],order[rng.next()%i]);
        auto start=seconds();
        for(int k=0;k<int(data.size());k+=batch){
            int n=min(batch,int(data.size())-k);
            for(int j=k;j<k+n;j++){
                const auto& r=data[order[j]];
                float y=model.one(r,1.f/n);
                float d=squish(y)-squish(r.label/200.f);loss+=d*d;
            }
            float frac=float(model.step)/(epochs*chunk);
            float lr=peak*(.1f+.9f*(1.f+cosf(frac*3.14159265f))*.5f);
            grad+=model.update(lr,decay);
        }
        double elapsed=seconds()-start;
        Rates rates;double err=0,offset=0,mae=0;
        for(const auto& r:test){
            float y=model.one(r,0,&rates);
            float d=squish(y)-squish(r.label/200.f);
            err+=d*d;offset+=d;mae+=abs(200*y-r.label);
        }
        size_t n=test.size();
        cout<<"{\"epoch\":"<<e+1<<",\"loss\":"<<loss/data.size()<<",\"valid\":"<<err/n
          <<",\"mae\":"<<mae/n<<",\"offset\":"<<offset/n<<",\"grad\":"<<sqrt(grad/chunk)
          <<",\"low\":"<<double(rates.lo)/rates.n<<",\"high\":"<<double(rates.hi)/rates.n
          <<",\"opt_s\":"<<elapsed<<",\"seconds\":"<<seconds()<<"}"<<endl;
        if(e+1==end||e+1==1||e+1==epochs/2)model.save(out+"-"+to_string(e+1));
    }
    ofstream f(out+".e"+to_string(end),ios::binary);
    transfer([&](void* p,size_t n){ensure(bool(f.write((char*)p,n)));});
}
int main(int argc,char** argv){
    ensure(argc>=12);int w=stoi(argv[4]),b=stoi(argv[5]);
    if(w==32&&b==1)train<32,1>(argv,argc);
    else if(w==64&&b==1)train<64,1>(argv,argc);
    else if(w==64&&b==4)train<64,4>(argv,argc);
    else throw runtime_error("unknown architecture");
}
