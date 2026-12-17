// Signed resampling under the null. Common +/-0.75 percentage point system effect.
#include <cmath>
#include <iostream>
#include <string>
#include <cstdint>
uint64_t state=0x779977581cca3331ULL;
unsigned next(){state^=state<<13;state^=state>>7;state^=state<<17;return state>>32;}
int main(int,char** argv){
    int a=std::stoi(argv[1]),b=std::stoi(argv[2]);
    double t=std::stod(argv[4]);
    constexpr int n=24,k=200,r=30000;
    int ok=0,bad=0;
    for(int s=0;s<r;s++){
        double sum=0,sq=0;
        double shift=(next()&1?.0075:-.0075);
        for(int i=0;i<n;i++){
            double p=0;
            for(int j=0;j<k;j++){
                int v=next()%100;
                p+=(v<a?0:v<a+b?.25:.5)*(next()&1?1:-1);
            }
            double m=p/k;
            sum+=m;sq+=m*m;
        }
        double h=t*std::sqrt((sq-sum*sum/n)/(n*(n-1)));
        ok+=std::abs(sum/n)<=h;
        bad+=std::abs(sum/n+shift)<=h;
    }
    std::cout<<"{\"trials\":"<<r<<",\"independent\":"<<double(ok)/r<<",\"common\":"<<double(bad)/r<<"}\n";
}
