#include "pairs.hpp"
#include "oracle.hpp"
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

void require(bool ok,const char* note) {
    if(!ok) throw std::runtime_error(note);
}
using oracle::List;
Board single(int id) {
    Board x;
    x.p[id/48]|=U(1)<<(id%48);
    return x;
}
Board both(int a,int b) {
    Board x=single(a);
    x.p[b/48]|=U(1)<<(b%48);
    return x;
}
oracle::Grid grid(const Board& x) {
    oracle::Grid g;
    for(int i=0;i<48;i++) g[i]=((x.p[0]>>i)&1)?0:((x.p[1]>>i)&1)?1:-1;
    return g;
}
List ref(const Board& x,int version,int side) {
    return oracle::read(grid(x),version,(x.kingFile[side]<=3?1:0)+(side?6:0));
}
List decoded(const Layout& l,const Rows& rows) {
    List out;
    for(auto r:rows) out.push_back(l.inverse.at(r));
    std::sort(out.begin(),out.end());
    return out;
}
void guard(const Rows& rows,int limit) {
    for(int lanes:{1,16}) {
        std::vector<uint16_t> out(limit+lanes-1+2,65535);
        size_t n=0;
        for(auto r:rows) {
            for(int i=0;i<lanes;i++) out.at(n+1+i)=i?65534:r;
            ++n;
        }
        require(n<=size_t(limit) && out.front()==65535 && out.back()==65535 &&
                std::equal(rows.begin(),rows.end(),out.begin()+1),"guard or payload");
    }
}
int weight(int i,int j) {return (131*i+17*j+i/7)%255-127;}
void numeric(const Layout& l,const Rows& start,const Rows& rm,const Rows& add,const List& end) {
    for(int j=0;j<1024;j++) {
        int32_t value=0;
        auto apply=[&](const Rows& a,int sign) {
            for(int k:a) {
                auto [u,v]=l.inverse.at(k);
                value+=sign*weight(tri(u,v),j);
            }
        };
        apply(start,1); apply(rm,-1); apply(add,1);
        int64_t target=0;
        for(auto [lo,hi]:end) {
            int64_t i=hi*(hi-1)/2+lo;
            target+=(i*131+j*17+i/7)%255-127;
        }
        require(value==target,"lane mismatch");
    }
}
void applyRows(Rows& cache,const Rows& rm,const Rows& add) {
    for(auto k:rm) {
        auto it=std::find(cache.begin(),cache.end(),k);
        require(it!=cache.end(),"missing removal");
        cache.erase(it);
    }
    cache.insert(cache.end(),add.begin(),add.end());
    std::sort(cache.begin(),cache.end());
}

template<class T>
void check(const T& t,int version,Board x,Board y,bool stress=false) {
    auto forward=change(t,x,y), undo=change(t,y,x);
    auto before=t.emit(x,{}), after=t.emit(y,{});
    for(int c=0;c<2;c++) {
        List a=ref(x,version,c), b=ref(y,version,c);
        auto rm=forward.removed.rows[c], add=forward.added.rows[c];
        require(decoded(t.l,before.rows[c])==a && decoded(t.l,after.rows[c])==b,"rebuild");
        require(decoded(t.l,rm)==oracle::difference(a,b),"wrong removals");
        require(decoded(t.l,add)==oracle::difference(b,a),"wrong additions");
        require(undo.removed.rows[c]==add && undo.added.rows[c]==rm,"reverse delta");
        auto cache=before.rows[c];
        applyRows(cache,rm,add);
        require(decoded(t.l,cache)==b,"make");
        applyRows(cache,undo.removed.rows[c],undo.added.rows[c]);
        require(decoded(t.l,cache)==a,"undo");
        if(stress) {
            for(auto* p:{&rm,&add,&before.rows[c],&after.rows[c]}) guard(*p,t.l.limit);
            numeric(t.l,before.rows[c],rm,add,b);
            numeric(t.l,after.rows[c],add,rm,a);
        }
    }
}

Board populate(std::array<int,8> count) {
    Board x;
    for(int f=0;f<8;f++) for(int i=0;i<count[f];i++) x.p[0]|=U(1)<<(8*i+f);
    return x;
}
void screen(int v,Rule r) {
    Conventional B(r);
    Derived A(r);
    require(B.l.inverse==A.l.inverse && A.l.limit==B.l.limit,"helper mismatch");
    int support=0;
    std::vector<bool> dense(1488);
    for(int i=0;i<96;i++) for(int j=i+1;j<96;j++) {
        bool expected=oracle::allows(v,i%48,i/48,j%48,j/48);
        int k=A.l.index(i,j);
        require(((A.incident[i]>>j)&1)==expected && ((B.mask[i][j/48]>>(j%48))&1)==expected,"adjacency");
        require((k>=0)==expected && A.l.index(j,i)==k,"membership");
        if(expected) {
            require(A.l.inverse.at(k)==Pair{i,j} && 59808+tri(i,j)<=65535,"rank");
            if(v==0) {
                int slot=B.directV0(i,j);
                require(!dense.at(slot),"G1 collision");
                dense.at(slot)=true;
            }
            ++support;
        }
        for(int g=0;g<8;g++) {
            int a=oracle::name(i%48,i/48,g), b=oracle::name(j%48,j/48,g);
            if(a>b) std::swap(a,b);
            int m=A.l.index(a,b);
            require((m>=0)==expected,"closure");
            if(expected) require(A.l.action[g].at(k)==m && A.l.action[g].at(m)==k &&
                           A.l.inverse.at(m)==Pair{a,b},"action");
        }
    }
    require(support==std::array{1488,2352,1248}[v] && support==int(A.l.inverse.size()),"support");
    require(A.l.limit==std::array{96,120,96}[v],"capacity");
    auto witness=populate(A.l.witness);
    require(int(ref(witness,v,0).size())==A.l.limit,"loose bound on known variant");
    int calls=0;
    auto test=[&](Board x,Board y,bool stress=false) {
        check(B,v,x,y,stress);
        check(A,v,x,y,stress);
        ++calls;
    };
    test({},{},true);
    for(int i=0;i<96;i++) {
        test({},single(i));
        for(int j=i+1;j<96;j++) if(i%48!=j%48) {
            auto x=both(i,j);
            test(x,single(i)); test(x,single(j)); test(x,{});
        }
    }
    int finite=calls;
    // Supplemental after first pass. Exhaust the 3 x 3 local alphabet at two squares.
    for(int i=0;i<48;i++) {
        bool invalid=false;
        try {both(i,i+48).check();} catch(const std::invalid_argument&) {invalid=true;}
        require(invalid,"co-occupancy");
        for(int j=i+1;j<48;j++) {
            std::array<Board,9> states{};
            for(int code=0;code<9;code++) {
                if(code%3) states[code].p[code%3-1]|=U(1)<<i;
                if(code/3) states[code].p[code/3-1]|=U(1)<<j;
            }
            for(auto x:states) for(auto y:states) test(x,y);
        }
    }
    int local=calls-finite;
    test({},witness,true);
    test({},populate({6,6,4}),true);
    test(populate({6,6,4}),populate({0,0,0,0,0,4,6,6}),true);
    Board swap=both(0,1); swap.kingFile[0]=3;
    test(both(0,1),swap,true);
    test(both(0,1),both(0,49),true);
    // Full regeneration from relation-derived cases, including both endpoints dirty.
    for(auto [i,j]:A.l.inverse) test({},both(i,j));
    std::ifstream input("traces.txt");
    std::string line,tag,root;
    Board stack[3];
    int edges=0,leaves=0,roots=0;
    while(std::getline(input,line)) {
        std::istringstream in(line);
        int d,leaf;
        Board y;
        require(bool(in>>tag>>d>>leaf>>y.p[0]>>y.p[1]>>y.kingFile[0]>>y.kingFile[1]) &&
                d>=0 && d<=2,"trace input");
        if(!d) {root=tag; ++roots; test({},y);}
        else {
            require(tag==root,"trace ordering");
            test(stack[d-1],y,tag[0]>'9');
            ++edges;
        }
        stack[d]=y;
        if(leaf) {test(stack[0],y); ++leaves;}
    }
    require(roots==40 && edges==2235,"incomplete trace");
    std::cout<<"V"<<v<<" support="<<support<<" limit="<<A.l.limit<<" witness=";
    for(int n:A.l.witness) std::cout<<n;
    std::cout<<" transformed="<<4560*8<<" finite="<<finite<<" local="<<local<<" generated="<<A.l.inverse.size()
             <<" roots="<<roots<<" D1="<<edges<<" D2="<<leaves<<" all_calls="<<calls<<"\n";
}

int main() {
    try {
        Rule v0{3,3},v1{7,7},v2{3,2};
        for(int i=0;i<3;i++) screen(i,std::array{v0,v1,v2}[i]);
        bool refused=false;
        try {Derived invalid({3,3,true});} catch(const std::invalid_argument&) {refused=true;}
        // Same white endpoints a2,a4. Moving a non-pawn onto a3 changes validity.
        auto clear=[](U blockers){return !(blockers & (U(1)<<8));};
        require(refused && clear(0) && !clear(1<<8),"unsupported blocker");
        std::cout<<"blocker refused\n";
        auto kill=[&](Fault f,Board x,Board y,const char* name,const char* reason) {
            Derived t(f==small?v1:v0,f);
            try {check(t,f==small?1:0,x,y);}
            catch(const std::exception& e) {
                require(std::string(e.what())==reason,"wrong failure cause");
                std::cout<<"killed "<<name<<" "<<reason<<"\n";
                return;
            }
            throw std::runtime_error("surviving mutant");
        };
        kill(blind,both(0,1),both(0,49),"blind","wrong removals");
        kill(twice,{},both(0,1),"twice","rebuild");
        auto moved=both(0,1); moved.kingFile[0]=3;
        kill(stale,both(0,1),moved,"stale","wrong removals");
        kill(small,{},populate({6,6,3}),"small","row or capacity");
        std::cout<<"PASS\n";
    } catch(const std::exception& e) {
        std::cerr<<"FAIL "<<e.what()<<"\n";
        return 1;
    }
}
