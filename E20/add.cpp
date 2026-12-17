// Matched learner. Same labels and activation of scores, penalized corrections
// around fixed material or historical H. L-BFGS with full-pass line search.
#include <iostream>
#include <vector>
#include <cmath>
#include <fstream>
#include <sstream>
#include <numeric>
#include <iomanip>
#include <cstdint>
#include <algorithm>
#include <stdexcept>
#include <chrono>
using namespace std;
using V=vector<double>;
struct Row{uint16_t x[32];short cp,m;uint8_t n,stm,kw,kb;short h[16];};
static_assert(sizeof(Row)==104);
constexpr int anchor[]={2,6,5,18,2,28,29,-13,-10,7,26,-3,-16,-6,-3,-1};
constexpr double sd[]={1.5,5,6,16,4,24,24,18,18,5,22,7,16,12,4,8};
int flip(int j){return (j+(j>=384?-384:384))^56;}
int quadrant(int k){return k/8>=2?3:k%8<3?0:k%8<5?1:2;}
double sig(double x){return 1/(1+exp(-x/200));}
void check(bool x){if(!x)throw runtime_error("additive");}
double dot(const V& a,const V& b){return inner_product(a.begin(),a.end(),b.begin(),0.);}
void inc(V& a,double s,const V& b){for(int i=0;i<int(a.size());i++)a[i]+=s*b[i];}
struct Fit{
    int buckets;bool terms;
    double penal;
    vector<Row> data;
    vector<double> target;
    int calls=0;
    Fit(string path,int n,int b,bool t,double p):buckets(b),terms(t),penal(p){
        ifstream f(path,ios::ate|ios::binary);check(bool(f)&&size_t(f.tellg())%104==0);
        if(n==0)n=f.tellg()/104;
        data.resize(n);f.seekg(0);check(bool(f.read((char*)data.data(),n*104)));
        for(auto& s:data)target.push_back(sig(s.cp));
    }
    double compute(const V& v,V& grad){
        grad.assign(v.size(),0.);calls++;
        double loss=0;
        int offset=17;
        for(int i=0;i<int(data.size());i++){
            auto& r=data[i];
            double y=r.m+30*v[0];
            if(terms)for(int j=0;j<16;j++)y+=r.h[j]*(anchor[j]+sd[j]*v[j+1]);
            int changes[128],n=0;
            if(buckets){
                // A single base row per active piece from mover view is sufficient for
                // unconditioned additive terms. Weighted bucket residuals in both views.
                int q[2]={quadrant(r.kw),quadrant(r.kb^56)};
                for(int j=0;j<r.n;j++)changes[n++]=offset+(r.stm?flip(r.x[j]):r.x[j]);
                if(buckets==4){
                    for(int c:{0,1}){
                        int id=offset+768+768*(q[c]+(c^r.stm)*4);
                        for(int j=0;j<r.n;j++)changes[n++]=id+(c?flip(r.x[j]):r.x[j]);
                    }
                }
                for(int j=0;j<r.n;j++)y+=9*v[changes[j]];
                for(int j=r.n;j<n;j++)y+=4.5*v[changes[j]];
            }
            double prob=sig(y),err=prob-target[i];
            loss+=err*err;
            double a=.01*err*prob*(1-prob);
            grad[0]+=a*30;
            if(terms)for(int j=0;j<16;j++)grad[j+1]+=a*r.h[j]*sd[j];
            for(int j=0;j<r.n&&j<n;j++)grad[changes[j]]+=9*a;
            for(int j=r.n;j<n;j++)grad[changes[j]]+=4.5*a;
        }
        for(size_t j=0;j<v.size();j++){
            double lambda=penal*(j==0?.1:1.);
            loss+=lambda*v[j]*v[j];grad[j]+=2*lambda*v[j];
        }
        return loss;
    }
    void save(const V& v,string file){
        ofstream f(file+".add",ios::binary),raw(file+".double",ios::binary);
        int header[]={0x3032414a,1,buckets,terms,768,1,64,64,64,26000,1,int(round(30*v[0]*64))};
        f.write((char*)header,sizeof header);raw.write((char*)v.data(),8*v.size());
        auto add=[&](double x){int a=int(round(x*64));check(abs(a)<65536);f.write((char*)&a,4);};
        for(int j=0;j<16;j++)add(terms?anchor[j]+sd[j]*v[j+1]:0);
        for(int i=17;i<int(v.size());i++)add((i<17+768?9:4.5)*v[i]);
        f.close();raw.close();check(bool(f)&&bool(raw));
    }
    void run(int passes,string prefix){
        int dim=17+(buckets==0?0:buckets==1?768:768*9);
        V x(dim),g(dim),p(dim),g2(dim);
        vector<V> dx,dg;
        double fx=compute(x,g);
        while(calls<passes){
            p=g;V alpha(dx.size()),inv(dx.size());
            for(int j=int(dx.size())-1;j>=0;j--){
                inv[j]=1/dot(dx[j],dg[j]);
                alpha[j]=dot(p,dx[j])*inv[j];
                inc(p,-alpha[j],dg[j]);
            }
            double scale=dx.empty()?1/max(1.,sqrt(dot(g,g))):dot(dx.back(),dg.back())/dot(dg.back(),dg.back());
            for(auto& u:p)u*=scale;
            for(int j=0;j<int(dx.size());j++)inc(p,alpha[j]-inv[j]*dot(dg[j],p),dx[j]);
            double step=-1,deriv=dot(p,g);
            V y;double fy;
            do{
                y=x;inc(y,step,p);fy=compute(y,g2);
                if(fy<=fx+step*.0001*deriv)break;
                step*=.5;
            }while(calls<passes);
            if(fy>=fx)break;
            V s=y;inc(s,-1,x);
            V d=g2;inc(d,-1,g);
            if(dot(s,d)>1.e-12){
                if(dx.size()==8){dx.erase(dx.begin());dg.erase(dg.begin());}
                dx.push_back(s);dg.push_back(d);
            }
            fx=fy;x=y;g=g2;
            cout<<setprecision(12)<<calls<<" "<<fx/data.size()<<" "<<sqrt(dot(g,g))<<endl;
        }
        save(x,prefix);
    }
};
int main(int argc,char** argv){
    check(argc==8);
    Fit f(argv[1],stoi(argv[2]),stoi(argv[3]),stoi(argv[4]),stod(argv[5]));
    f.run(stoi(argv[6]),argv[7]);
}
