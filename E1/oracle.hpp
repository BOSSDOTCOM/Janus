// Independent square-array specification. No bitboard or table machinery.
namespace oracle {
using Grid = std::array<int,48>; // -1 empty, 0 white, 1 black
using Key = std::pair<int,int>;
using List = std::vector<Key>;

int name(int square,int color,int flags) {
    int x=square%8, y=square/8;
    if(flags&1) x=7-x;
    if(flags&2) y=5-y;
    if(flags&4) color=1-color;
    return (color*6+y)*8+x;
}
bool allows(int version,int i,int a,int j,int b) {
    if(i==j) return false;
    int distance=std::abs(i%8-j%8);
    switch(version) {
        case 0: return distance<2;
        case 1: return distance<3;
        case 2: return distance==1 || (distance==0 && a==b);
        default: throw std::invalid_argument("oracle rule");
    }
}
List read(const Grid& g,int v,int flags) {
    List result;
    for(int i=0;i<48;i++) if(g[i]>=0)
        for(int j=i+1;j<48;j++) if(g[j]>=0 && allows(v,i,g[i],j,g[j])) {
            int x=name(i,g[i],flags), y=name(j,g[j],flags);
            result.emplace_back(std::min(x,y),std::max(x,y));
        }
    std::sort(result.begin(),result.end());
    return result;
}
List difference(const List& a,const List& b) {
    List out;
    for(Key k:a) if(!std::binary_search(b.begin(),b.end(),k)) out.push_back(k);
    return out;
}
}
