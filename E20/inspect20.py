"""Experiment-only one-iteration control. Instrumentation compiled out of the clock path."""
from build20 import *
import build15
def adapt(h,c,model):
 h=replace(h,'struct Stop {};',r'''
struct Counters {
    U changes=0,cut=0,quietcut=0,scouts=0,stand=0;
    int first=-1;
    U state,seen[3]{};
    Line saved[3];
    int cp[3]{};
    void sample(int slot,int value,int p,const unsigned short* path){
        auto& q=seen[slot];
        ++q;
        if(!state)return;
        state^=state<<13;state^=state>>7;state^=state<<17;
        if(state%q)return;
        auto& l=saved[slot];l.length=p;
        std::copy_n(path,p,l.moves);cp[slot]=value;
    }
};
struct Stop {};''')
 h=replace(h,'Trace trace;', 'Trace trace;\n    Counters* audit=nullptr;')
 h=replace(h,'if constexpr(Inspect)++trace.evals;', 'if constexpr(Inspect)++trace.evals;')
 h=replace(h,'if(best>=b)return finish(best,n==0);','if(best>=b){if constexpr(Inspect)++audit->stand;return finish(best,n==0);}')
 h=replace(h,'if(best>=b){\n                known','if(best>=b){\n                if constexpr(Inspect){audit->cut+=d>0;audit->quietcut+=d==0;}\n                known')
 h=replace(h,'trail[p]=static_cast','if constexpr(Inspect){++audit->changes;if(!p&&!i)audit->first=k;}\n            trail[p]=static_cast')
 h=replace(h,'auto request=[&]', 'if constexpr(Inspect)audit->scouts+=scout;\n            auto request=[&]')
 # Sample edge of evaluation, preserving the path, never accepting a cached score as a leaf.
 call='score(board,p)' if model=='net' else 'score(board)'
 h=replace(h,'return finish('+call+',true);','int leaf='+call+';if constexpr(Inspect)audit->sample(2,leaf,p,trail);return finish(leaf,true);')
 h=replace(h,'best='+call+';','best='+call+';if constexpr(Inspect)audit->sample(q==job.config.q?0:1,best,p,trail);')
 h=replace(h,'void execute(int& bestMove){',r'''
    int one(int advice,Line& out,U& nodes,Trace& t,Counters& stats){
        if(advice>=0){previous.length=1;previous.moves[0]=advice;}
        if constexpr(Inspect)audit=&stats;
        auto value=prove(0,job.depth,job.config.q,-infinity,infinity,true,out);
        if(!value.backed)throw std::logic_error("unproved single iteration");
        nodes=count;
        if constexpr(Inspect)t=trace;
        return value.score;
    }
    void execute(int& bestMove){''')
 return h,c
def singles(k,settings=None,policy=1,portable=False):
 from validation import families
 d=O/('diagnostic-'+k)
 args=[]
 if k=='H':
    build15.emit(d,build15.prior)
    h=(d/'play.h').read_text()
    (d/'play.h').write_text(adapt(h,'','H')[0])
 else:
    w,b=families[k]
    generate(d,'net' if w>2 else 'add',True)
    args=['-DHAS_MODEL','-lbcrypt',f'-DBUCKETS={b}']
    if w>2:
        args+=['-DNN',f'-DWIDTH={w}',f'-DPOLICY={1 if policy==4 else policy}']
        if policy==4:args.append('-DAUTO_HEAD')
    else:args += [f'-DTERMS={w-1}']
 out=d/('one'+('P' if portable else '')+'.exe')
 (d/'single.cpp').write_bytes((R/'single.cpp').read_bytes())
 build(d/'single.cpp',out,*args,'-Wno-unused-parameter',portable=portable)
 return out
def singles_path(k):return O/('diagnostic-'+k)/'one.exe'
def trial():
 pin(4)
 for k in ['H','N32','Joint']:
    print(k,sha(singles(k)),flush=True)
if __name__=='__main__':trial()
