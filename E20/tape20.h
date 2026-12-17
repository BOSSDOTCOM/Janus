// E20 diagnostic only. Included inside janus::play, never reachable in play.
namespace learned {
#include "weights.h"
}
using Network=neuro::Net<64,1>;
inline Network weights;
inline conventional::Linear<1,true> joint;
namespace tape {
    constexpr int H=0,N=1,A=2,Bare=3;
    constexpr int plain=0,save=1,check=2,meter=3;
    struct Mark{Board b;int p;};
    std::vector<int> value;
    std::vector<Mark> marks;
    std::size_t index=0;
    volatile int cost_mask=0;
    int origin;
    long long wrong,dist;
    struct Empty{};
    template<int provider,int mode>struct Lens{
        static constexpr bool safe_to_share=true;
        explicit Lens(bool){}
        using State=Network::State;
        std::conditional_t<provider==N,State[horizon+1],Empty> cells;
        void start(const Board& b){
            if constexpr(provider==N)weights.refresh(b,cells[0]);
        }
        void child(int ply,const Board& prev,Move m,const Board& b){
            if constexpr(provider==N)weights.step(prev,b,m,cells[ply],cells[ply+1]);
        }
        int actual(const Board& b,int p)const{
            if constexpr(provider==H)return learned::fast<false>(b);
            if constexpr(provider==N)return weights.score(cells[p],b.side);
            if constexpr(provider==A)return joint.score(b);
            return 0;
        }
        int get(const Board& b,int p){
            int v=actual(b,p);
            if constexpr(mode==plain)return v;
            if constexpr(mode==save){
                value.push_back(v);
                marks.push_back({b,p});
                return v;
            }
            if(index>=value.size())throw std::logic_error("extra question");
            auto i=index++;
            if constexpr(mode==check){
                neuro::require(p==marks[i].p&&b==marks[i].b,"different question");
                if(origin==provider)neuro::require(v==value[i],"answer drift");
                wrong+=v!=value[i];
                dist+=std::abs(v-value[i]);
            }
            if constexpr(provider==Bare)return value[i];
            return value[i]+(cost_mask&v);
        }
    };
}
