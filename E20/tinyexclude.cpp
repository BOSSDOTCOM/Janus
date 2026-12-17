// Scan whole E20 games and available legacy paths. Grid is the audited 0x88 replay.
#include "grid20.h"
#include <bitset>
static bitset<262144> excluded;
static void line(string_view text){
    Grid q;
    int count=32;
    size_t i=0;
    while(i<text.size()){
        auto end=text.find(' ',i);if(end==text.npos)end=text.size();
        auto m=text.substr(i,end-i);i=end+1;
        if(m.empty())continue;
        int x=square(m),y=square(m.substr(2));
        count-=!!q.cell[y]||(abs(q.cell[x])==1&&(x&7)!=(y&7));
        q.apply(m);
        if(count!=3)continue;
        int w=fold(q.king[0]),b=fold(q.king[1]);
        for(int j=0;j<64;j++){
            int h=q.cell[expand(j)];
            if(abs(h)!=1)continue;
            auto p=j;
            if(h<0){p^=56;swap(w,b);b^=56;w^=56;}
            if((p&7)>3){p^=7;w^=7;b^=7;}
            excluded.set(p*4096+w*64+b);
            break;
        }
    }
}
int main(int argc,char** argv){
    ensure(argc==2);
    string s;
    ifstream in(argv[1]);ensure(in.good());
    while(getline(in,s))line(s);
    while(getline(cin,s)){
        size_t i=0;
        for(int j=0;j<8;j++){
            i=s.find(' ',i);
            ensure(i!=s.npos);i++;
        }
        line(string_view(s).substr(i));
    }
    for(int i=0;i<262144;i++)if(excluded.test(i))cout<<i<<'\n';
}
