// Run the deployed arithmetic against independent wide scalar computation on each edge.
#include "net.h"
#include "linear.h"
#include <sstream>
using namespace neuro;
using namespace std;
const string initial="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
template<class Model>struct Trial{
    using State=typename Model::State;
    Model m;
    unsigned long long edges=0,checks=0,refreshes=0,specials[8]{};
    void assert_same(const Board& b,const State& s){
        State x,y;m.refresh(b,x);int v=m.scalar(b,y);
        require(x.a[0]==s.a[0]&&x.a[1]==s.a[1]&&s.material==x.material,"incremental");
        require(y.a[0]==x.a[0]&&y.a[1]==x.a[1]&&x.material==y.material,"scalar");
        require(v==m.score(s,b.side),"score");
        checks++;
    }
    State descend(const Board& b,const State& s,Move mv,Board& child){
        State t;
        child=core::play(b,mv);
        m.step(b,child,mv,s,t);
        assert_same(child,t);
        ++edges;specials[mv.special==1?0:mv.special==2?1:mv.promo?1+mv.promo:mv.capture?6:7]++;
        for(int p:{0,1})refreshes+=m.bucket(b,p)!=m.bucket(child,p);
        return t;
    }
    void stress(){
        State x;
        x.material=0;
        for(int k=-32768;k<=32767;k++){
            for(auto& p:x.a)p.fill(short(k));
            auto t=max(0,min(1024,k));
            long long q=(t*t+64)/128;
            long long expected=m.intercept*8192LL;
            for(auto& r:m.head)for(auto a:r)expected+=a*q;
            int score=int((expected+(expected<0?-32768:32768))/65536);
            require(clamp(score,-26000,26000)==m.score(x,0),"activation");
        }
    }
    void run(string path,bool all){
        if(!path.empty()){m.load(path);stress();}
        string line;
        while(getline(cin,line)){
            auto marker=line.find('|');
            Board b=core::parse(marker==0?initial:line.substr(0,marker));
            State s;m.refresh(b,s);assert_same(b,s);
            if(marker!=string::npos){
                istringstream commands(line.substr(marker+1));string u;
                while(commands>>u){
                    if(all){
                        auto keep=s;
                        Move buf[256];int n=core::generate(b,buf);Board tmp;
                        for(int i=0;i<n;i++)descend(b,s,buf[i],tmp);
                        require(s.a[0]==keep.a[0]&&s.a[1]==keep.a[1]&&s.material==keep.material,"sibling");
                    }
                    auto mv=core::rules::parse_move(b,u);
                    Board next;
                    s=descend(b,s,mv,next);b=next;
                }
            }
            cout<<m.score(s,b.side)<<' '<<s.material;
            for(auto& v:s.a)for(auto x:v)cout<<' '<<x;
            cout<<'\n';
        }
        cerr<<checks<<' '<<edges<<' '<<refreshes;
        for(auto u:specials)cerr<<' '<<u;
        cerr<<endl;
    }
};
template<int W,int B>void call(char** argv,bool all){
    auto p=make_unique<Trial<Net<W,B>>>();
    p->run(argv[3],all);
}
int main(int argc,char** argv){
    janus::initialize();
    require(argc==4||argc==5,"args");
    int w=stoi(argv[1]),b=stoi(argv[2]);
    if(w==32&&b==1)call<32,1>(argv,argc==5);
    else if(w==64&&b==1)call<64,1>(argv,argc==5);
    else if(w==64&&b==4)call<64,4>(argv,argc==5);
    else throw logic_error("model type");
}
