static_assert(sizeof(Slot)==sizeof(proof::detail::Slot));
inline void checkit(bool b){if(!b)throw std::logic_error("inheritance invariant");}
struct Site {
    U start,hash;
    int ply,d,a,b,lo,hi;
    std::string path;
    bool operator==(const Site&) const =default;
};
struct Snapshot {
    std::vector<Slot> score;
    full::Entry hints[2048];
    int killers[full::maxply][2], hist[2][4096];
    bool ready=false;
    Reply bound;
    full::Line line;
    U delta=0;
};
inline Snapshot* snapshot=nullptr;
inline const Site* target=nullptr;
inline int mode=0, mask=0, horizon=0;
inline U applied[2]{};
inline bool found=false;
inline std::vector<Site> eligible;
inline void reward(full::Search& s,int p,int side,int k,int d){
    checkit(k>0&&k<32768&&d>0&&p<full::maxply);
    auto& ref=s.killers[p];
    if(ref[0]!=k){ref[1]=ref[0];ref[0]=k;}
    int& h=s.hist[side][k/8];
    h+=d*d-(h*d*d)/16384;
}
