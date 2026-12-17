"""Source-to-source adapter, with checked and enumerated edits to a private copy."""
# The portable CMake build needs only the deterministic adapter.
import sys
if __name__ == '__main__' and sys.argv[1:2] == ['--generate-player']:
    import hashlib
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
else:
    from util20 import *
src=root/'engine/v01'
def replace(s,k,v):
 assert s.count(k)==1,k
 return s.replace(k,v)
def generate(folder,model='net',experiment=False):
 folder.mkdir(parents=True,exist_ok=True)
 assert sha(src/'play.h')=='feafc3e66555b01960695b38a9b7b467fb749b34081b076df9ff223c120e126b'
 assert sha(src/'uci.cpp')=='0c5441ec1da36ab4b86c9b4288aff98c1bcc430aad33f3d0a6637badee10c637'
 h=(src/'play.h').read_bytes().decode()
 c=(src/'uci.cpp').read_bytes().decode()
 if model=='net':
    h='#include "net.h"\n'+h
    a=h.index('struct Evaluator {');b=h.index('struct Trace {')
    h=h[:a]+'''using Network=neuro::Net<WIDTH,BUCKETS>;
inline Network weights;
struct Evaluator {
    static constexpr bool safe_to_share=true;
    explicit Evaluator(bool){}
    Network::State states[horizon+1];
#if POLICY==2
    Move edges[horizon];
    const Board* node[horizon+1];
    int valid=0;
#endif
    void start(const Board& b){
#if POLICY==2
        node[0]=&b;
#endif
#if POLICY!=0 && POLICY!=3
        weights.refresh(b,states[0]);
#endif
    }
    void child(int ply,const Board& parent,Move m,const Board& b){
#if POLICY==2
        edges[ply]=m;node[ply+1]=&b;
        valid=std::min(valid,ply);
#elif POLICY==1
        weights.step(parent,b,m,states[ply],states[ply+1]);
#endif
    }
    int get(const Board& b,int ply){
#if POLICY==0
        weights.refresh(b,states[ply]);
#elif POLICY==2
        while(valid<ply){
            int j=valid++;
            weights.step(*node[j],*node[j+1],edges[j],states[j],states[j+1]);
        }
#elif POLICY==3
        return weights.scalar(b,states[ply]);
#endif
        return weights.score(states[ply],b.side);
    }
};
'''+h[b:]
    h=replace(h,'score(const Board& b)','score(const Board& b,int p)')
    h=replace(h,'return eval(b);','return eval.get(b,p);')
    assert h.count('score(board)')==2;h=h.replace('score(board)','score(board,p)')
    h=replace(h,'path[0]=j.past.back();','path[0]=j.past.back();eval.start(path[0].b);')
    h=replace(h,'child.b=core::play(board,m);','child.b=core::play(board,m);eval.child(p,board,m,child.b);')
    c=replace(c,'id author Project Janus','id author Project Janus NNUE "+neuro::identity+"')
    c=replace(c,'int main(){','''int main(int argc,char** argv){
try{
    neuro::require(argc==2||argc==3,"expected model file and optional SHA256");
    janus::play::weights.load(argv[1],argc==3?argv[2]:"");
}catch(const std::exception& e){std::cerr<<"invalid JN20 "<<e.what()<<std::endl;return 2;}
''')
    # An experimental binary always plays its loaded model. Reject misleading configuration.
    c=replace(c,'    else if(name=="Evaluation")c.positional=choice("Positional","Material");','')
    c=replace(c,'        "option name Evaluation type combo default Positional var Material var Positional\\n"','')
 elif model=='add':
    h='#include "linear.h"\n'+h
    h=replace(h,'struct Evaluator {','inline conventional::Linear<BUCKETS,TERMS> weights;\nstruct Evaluator {')
    h=replace(h,'return positional?full::positional(b):evaluate(b);','return weights.score(b);')
    c=replace(c,'id author Project Janus','id author Project Janus ADD "+neuro::identity+"')
    c=replace(c,'int main(){','int main(int argc,char** argv){try{ neuro::require(argc==2||argc==3,"model file");janus::play::weights.load(argv[1],argc==3?argv[2]:"");}catch(...){return 2;}')
    c=replace(c,'    else if(name=="Evaluation")c.positional=choice("Positional","Material");','')
    c=replace(c,'        "option name Evaluation type combo default Positional var Material var Positional\\n"','')
 else:raise ValueError(model)
 if experiment:
    from inspect20 import adapt
    h,c=adapt(h,c,model)
 for f,t in [('play.h',h),('uci.cpp',c)]:(folder/f).write_bytes(t.encode())
if __name__ == '__main__' and sys.argv[1:2] == ['--generate-player']:
    generate(Path(sys.argv[2]))
    raise SystemExit(0)

def neural(w,b,policy=1,portable=False,experiment=False):
 assert w in (32,64) and b in (1,4) and policy in (0,1,2,3,4)
 folder=O/('inspect' if experiment else 'nn')
 generate(folder,experiment=experiment)
 out=folder/f'w{w}b{b}p{policy}{"p" if portable else ""}.exe'
 build(folder/'uci.cpp',out,f'-DWIDTH={w}',f'-DBUCKETS={b}',f'-DPOLICY={1 if policy==4 else policy}',*(['-DAUTO_HEAD'] if policy==4 else []),'-Wno-unused-parameter','-lbcrypt',portable=portable)
 return out
if __name__=='__main__':print(neural(*map(int,sys.argv[1:])))
def additive(b,h,portable=False,experiment=False):
 folder=O/('addinspect' if experiment else 'add')
 generate(folder,'add',experiment)
 out=folder/f'l{b}h{h}{"p" if portable else ""}.exe'
 build(folder/'uci.cpp',out,f'-DTERMS={h}',f'-DBUCKETS={b}','-lbcrypt',portable=portable)
 return out
