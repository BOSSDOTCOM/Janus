from pathlib import Path
import sys,subprocess as sp,time,json,concurrent.futures as cf,hashlib
out=Path('../out/e11')
out.mkdir(parents=True,exist_ok=True)
def emit():
 s=Path('../E10/memory.h').read_text()
 s=s[:s.index('inline Result solve')]
 s=s.replace('#include "store.h"','#include "bank.h"').replace('namespace mem','namespace experiment').replace('Bank<M> cache','Bank11<M> cache').replace('class Worker','class Subject').replace('    Worker(','    Subject(')
 s=s.replace('    full::Search state;', 'public:\n    full::Search state;')
 s=s[:s.index('        auto& root=')]+'''        U h=frame.hash;
        NOTE(meters.hash=(meters.hash*1000003)^h^U(unsigned(a))^(U(unsigned(b))<<32)^p;)
        if constexpr(M)if(d&&p){
            auto& x=cache.at(h);
            bool useful=x.upper<=a||x.lower>=b;
            if((M==2||M==14||useful)&&cache.good(x,state.path,trail,p,d,q,h)&&useful){
                NOTE(meters.hit++;)
                return {x.upper<=a?x.upper:x.lower,false};
            }
        }
        auto finish=[&](int v,bool backed)->Reply{
            if constexpr(M)if(d&&p){
                auto& x=cache.at(h);
                if(!cache.good(x,state.path,trail,p,d,q,h)){
                    cache.put(x,state.path,trail,p,d,q,h);
                    x.lower=-infinity;x.upper=infinity;
                }
                if(backed||v>initial)x.lower=std::max<int>(x.lower,v);
                if(backed||v<b)x.upper=std::min<int>(x.upper,v);
                if(x.lower>x.upper)throw std::logic_error("join");
            }
            return {v,backed};
        };
'''+s[s.index('        auto evaluateHere'):]
 s=s.replace('METER(cache.c.ev++;)','').replace('METER(cache.c.moves+=n;)','').replace('METER(cache.c.hints+=tt>=0;)','')
 s=s.replace('child.hash=','if constexpr(M==8)if(d>1)cache.kept[p+1]=advance(cache.kept[p],state.path[0].b,child.b,m,board.side);\n            child.hash=')
 s=s.replace('Result execute','mem::Result execute').replace('depth>7','depth>((M==12||M==18)?10:7)||depth+state.qdepth>full::maxply').replace('        full::Answer out;', '        if constexpr(M==8)cache.kept[0]=core::occ(state.path[0].b);\n        full::Answer out;')
 s=s.replace('cache.close();return {out,count,cache.c};','return {out,count,{}};')
 (out/'worker.h').write_text(s+'}\n')
 s=Path('../E10/lab.cpp').read_text()
 s=s.replace('#include "games.h"','#include "worker.h"\nusing namespace experiment;')
 s=s[:s.index('    if(m==99')]+'''    NOTE(meters={};)
    if(m==90||m==91){need(n==1024&&e!=2&&!a,"reference");
        if(m==90){auto z=proof::solve(g,d,1,e);return {z.answer,z.visits,{}};}
        auto z=compact_proof::solve(g,d,1,e);return {z.answer,z.visits,{}};}
    if(m==92||m==93)return mem::solve(g,d,1,e,m==92?24:4,n,a);
    switch(m){
'''+''.join(f'case {m}:return Subject<{m}>(g,1,e,n,a).execute(d);\n' for m in range(22))+'''default:throw runtime_error("method");}
}
'''+s[s.index('U cpu()'):]
 s=s.replace('    auto games=read(arm);','    auto games=read(arm.starts_with("dev")?"../../E10/data/"+arm.substr(3):arm);')
 s=s[:s.index('pv,reads')]+'''pv,replay,steps,cert,packed,overflow,history,hit,hash,ns'''+s[s.index('\\n";',s.index('pv,reads')):]
 s=s[:s.index('for(U x:{c.reads')]+'''for(U x:{meters.replay,meters.steps,meters.cert,meters.packed,meters.overflow,meters.history,meters.hit,meters.hash})'''+s[s.index("cout<<','<<x;"):]
 s=s.replace('cal?20+(second&&!dup):1','cal?10+(second&&!dup):1')
 s=s.replace('    need(argc==10','''    if(argc==1){
    cout<<"id,worker,slot,alignment\\n";
'''+''.join(f'cout<<"{m},"<<sizeof(Subject<{m}>)<<","<<sizeof(experiment::Entry<{m}>)<<","<<alignof(experiment::Entry<{m}>)<<"\\n";\n' for m in range(22))+'''return 0;}
    need(argc==10''')
 (out/'run.cpp').write_text(s)
def build(n):
 exe=out/(n+'.exe')
 args=['clang++','-std=c++20','-O3','-march=native','-I.','-Wl,--stack,8388608']
 if n!='stat':args+=['-DFAST10']
 if n=='t1':args+=['-falign-functions=64','-falign-loops=32']
 args+=[str(out/'run.cpp'),'-o',str(exe)]
 start=time.perf_counter()
 sp.run(args,check=True)
 return n,[args,time.perf_counter()-start,exe.stat().st_size,hashlib.sha256(exe.read_bytes()).hexdigest()]
if __name__=='__main__':
 emit()
 with cf.ThreadPoolExecutor(3) as pool:r=dict(pool.map(build,['stat','t0','t1']))
 print(json.dumps(r,indent=2))
