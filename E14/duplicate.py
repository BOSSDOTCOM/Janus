"""Incremental cost of a second call. Exploratory warm repeat, not first-call latency."""
from lib import *
from price import signature
pin(4)
out=base/'out/e14'
p=out/'duplicate';p.mkdir(exist_ok=True)
raw=(out/'play.h').read_text()
h=(out/'lab14.h').read_text()+'''
namespace science {
__attribute__((noinline)) inline int isolated14(const Board& b,int model) {
    asm volatile("" ::: "memory");
    return run14(b,model);
}
inline int duplicate14(const Board& b,int model){
    int first=isolated14(b,model%100);
    if(model>=100){
        volatile int shadow=isolated14(b,model-100);
        (void)shadow;
    }
    return first;
}
}
'''
(p/'play.h').write_text(raw.replace('science::run14(b,model)','science::duplicate14(b,model)'))
(p/'lab14.h').write_text(h)
(p/'uci.cpp').write_text((out/'uci.cpp').read_text().replace('0,20);','0,120);').replace('max 20','max 120'))
sp.run(['clang++','-std=gnu++20','-DMODEL_READY','-O3','-march=native','-IE13','-IE14','-Iengine/v01','-static','-Wl,--no-insert-timestamp,--stack,16777216',p/'uci.cpp','-o',p/'x.exe'],check=True)
z={}
with Client(p/'x.exe') as c:
 for m in ['C','D','H']:
    result=[]
    for r in book('pilot')[:40]:
        for order in [(0,100),(100,0)]:
            both={}
            for k in order:
                c.set(Model=names14[m]+k,Diagnostics='true')
                both[k]=query(c,r['moves'],'depth 4')
            assert signature(both[0])==signature(both[100]) and both[0]['evals']==both[100]['evals']
            result.append([both[0]['evals'],both[0]['wall'],both[100]['wall']])
    z[m]=result
    ev,a,b=map(sum,zip(*result))
    print(m,ev,a,b,(b-a)/a,1e6*(b-a)/ev)
save('duplicate.json',z)
