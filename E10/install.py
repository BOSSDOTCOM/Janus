"""Produce the reviewed standalone compact variant without changing any parent file."""
from pathlib import Path
import sys
s=Path('../engine/proof.h').read_text()
s=s.replace('E9.','E10.').replace('janus::proof','janus::compact_proof')
s=s[:s.index('struct Slot {')]+"""// Root-local. Only nonroot full nodes. Maximum full depth SEVEN.
// Lane six contains p, d and a rejection tag until ply six, then
// the final move marked by bit 15. At ply six d can only be one.
struct Slot {
    unsigned short path[6];
    short lower,upper;
    void remember(const unsigned short* trail,int p,int d,U hash){
        std::copy_n(trail,p,path);
        path[5]=p==6?(trail[5]|32768):((hash>>55)<<6)|(d<<3)|p;
        lower=-infinity;
        upper=infinity;
    }
};
static_assert(sizeof(Slot)==16);
// Rebuild exclusively from previously generated legal moves, never from
// external data. This cannot run concurrently with mutation of the table.
inline Board replay(Board b,const Slot& rec,int p){
    using namespace core::geometry;
    for(int i=0;i<p;i++){
        int k=rec.path[i]&32767;
        int s=k>>9,t=(k>>3)&63;
        auto own=b.bb[b.side];
        unsigned char piece=(own[5]&sq(s))?5:target_type(own,sq(s));
        bool ep=piece==0&&t==b.ep;
        unsigned char victim=ep?0:(b.colors[!b.side]&sq(t))?target_type(b.bb[!b.side],sq(t)):6;
        unsigned char kind=ep?1:piece==5&&std::abs(s-t)==2?2:0;
        b=core::play(b,{s,t,k&7,victim!=6,piece,victim,kind});
    }
    return b;
}
"""+s[s.index('class Worker'):]
s=s[:s.index('        const Board& b=')]+"""        const auto& f=state.path[p];
        if(p==6){
            if(d!=1||rec.path[5]<32768)return false;
        }else if(rec.path[5]!=(((f.hash>>55)<<6)|(d<<3)|p))return false;
        int j=0;
        while(j<p&&(rec.path[j]&32767)==trail[j])++j;
        if(j==p)return true;
        // Alternative histories require an exact state and no possible repetition.
        return f.b.half<8-d-q&&replay(state.path[0].b,rec,p)==f.b;
    }
"""+s[s.index('    int priority'):]
s=s.replace('const Slot& x,int p','const Slot& rec,int p')
s=s[:s.index('                    slot->board=')]+"""                    slot->remember(trail,p,d,frame.hash);
"""+s[s.index('                }\n                if(backed'):]
s=s.replace('std::max(slot->lower,v)','std::max<int>(slot->lower,v)').replace('std::min(slot->upper,v)','std::min<int>(slot->upper,v)')
f=Path('../engine/compact.h')
if '--emit' in sys.argv:
 assert not f.exists()
 f.write_bytes(s.encode())
assert f.read_bytes()==s.encode()
print('compact source verified')
