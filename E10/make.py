from pathlib import Path
import subprocess as sp,sys
assert __debug__
sp.run([sys.executable,'-B','../axiom/pack.py'],check=True)
s=Path('../engine/proof.h').read_text()
s='#pragma once\n#include "store.h"\nnamespace mem{\nusing proof::detail::Reply;\ntemplate<int M>'+s[s.index('class Worker'):s.index('} // namespace detail')]
s=s.replace('std::vector<Slot> cache;', 'Bank<M> cache; int arch,eval;')
s=s[:s.index('    bool compatible')]+s[s.index('    int priority'):]
s=s[:s.index('        Slot* slot')]+'''        auto& root=state.path[0].b;
        U begin=count-1;
        int val;
        if(d&&p&&cache.get(root,board,trail,p,d,q,frame.hash,a,b,count,val))return {val,false};
        auto finish=[&](int v,bool backed)->Reply{
            if(d&&p)cache.put(root,board,trail,p,d,q,frame.hash,initial,b,v,backed,begin,count);
            return {v,backed};
        };
        auto evaluateHere=[&](){
            METER(cache.c.ev++;)
            return eval==2?slow(board):eval?full::positional(board):evaluate(board);
        };
'''+s[s.index('        auto check='):]
s=s.replace('state.evalMode?full::positional(board):evaluate(board)','evaluateHere()')
s=s.replace('if(!n&&','METER(cache.c.moves+=n;)\n        if(!n&&').replace('        full::Ranked','        METER(cache.c.hints+=tt>=0;)\n        full::Ranked')
s=s.replace('if(m.capture||m.promo)return admission::capture_score(b,m);','if(m.capture||m.promo)return arch==3?4000000+16*(values[m.victim]+(m.promo?values[m.promo]-100:0))-values[m.piece]:admission::capture_score(b,m);')
s=s.replace('bool scout=d&&i&&b>a+1;', 'bool scout=d&&i&&b>a+1&&arch!=1&&(arch!=2||d>=3);')
s=s.replace('int q,int evaluation)','int q,int evaluation,int n,int style)').replace('q,evaluation),cache(1024){}','q,evaluation==1),cache(n),arch(style),eval(evaluation){}')
s=s.replace('return {out,count};','cache.close();return {out,count,cache.c};')
s+='''inline Result solve(const full::Path& path,int d,int q,int e,int m,int slots,int arch=0){
    if(e<0||e>2||arch<0||arch>3||slots<=0)throw std::invalid_argument("contract");
    switch(m){
'''
for m in range(25):s+=f'    case {m}:return Worker<{m}>(path,q,e,slots,arch).execute(d);\n'
s+='''    default:throw std::invalid_argument("method");
    }
}
inline int bytes(int m){return !m?0:m<=2?184:m==4?40:m==5||(m>=14&&m<=21)?24:16;}
}
'''
Path('memory.h').write_text(s)
s=Path('../E9/games.h').read_text().replace('"search.h"','"memory.h"').replace('?"../E8/data/"','?"../E9/data/"')
Path('games.h').write_text(s)
