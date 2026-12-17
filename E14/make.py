from lib import *
import build
out=base/'out/e14';out.mkdir(exist_ok=True,parents=True)
build.out=out;build.derive()
def edit(f,a,b):
 p=out/f
 s=p.read_bytes().decode();assert a in s,a
 p.write_bytes(s.replace(a,b).encode())
edit('uci.cpp','number(val,0,12)','number(val,0,20)')
edit('uci.cpp','default 7 min 0 max 12','default 7 min 0 max 20')
edit('play.h','#include "evaluation.h"','#include "lab14.h"')
s=(home/'model.h').read_text()
color=s[s.index('inline int color'):s.index('inline int extension')]
color=color.replace('inline int color','__attribute__((noinline)) inline int taxcolor').replace('int own=dot(x,id);','int own=dot(x,9);').replace('return own-pressure*weight;', '''volatile int observe=own-pressure*weight;
    (void)observe;
    return x[0]+2*x[1]+6*x[2]+5*x[3];''')
extra='''
inline int cheap(const Board& b){
 int m=baseline(b,0);
 return 2*evaluate(b)-m+6*((baseline(b,2)-m)/8)+5*((baseline(b,4)-m)/4);
}
'''
if '--pilot' not in sys.argv:
 extra+=(root14/'fast.h').read_text()
for i,(lo,hi) in enumerate([(7,10),(13,16),(4,6),(11,12)],17):
 v=s[s.index('inline int color'):s.index('inline int extension')]
 v=v.replace('inline int color',f'inline int drop{i}').replace('int own=dot(x,id);',f'for(int j={lo};j<={hi};j++)x[j]=0;int own=dot(x,9);')
 if i==18:v=v.replace('return own-pressure*weight;','(void)pressure;(void)weight;return own;')
 extra+=v
calls=''.join(f'if(id=={i})return std::clamp(drop{i}(b,b.side,9)-drop{i}(b,!b.side,9),-26000,26000);' for i in range(17,21))
if '--pilot' not in sys.argv:calls+='if(id==15)return fast<false>(b);if(id==16)return fast<true>(b);'
(out/'lab14.h').write_text('#include "evaluation.h"\nnamespace science {\n'+color+extra+'''
inline int run14(const Board& b,int id){
 if(id==13)return std::clamp(cheap(b),-26000,26000);
 if(id==14)return std::clamp(taxcolor(b,b.side,9)-taxcolor(b,!b.side,9),-26000,26000);
 '''+calls+'return value(b,id);}}')
edit('play.h','science::value(b,model)','science::run14(b,model)')
def compile14(target,flags,src=out/'uci.cpp'):
 sp.run(['clang++','-std=gnu++20','-DMODEL_READY','-O3',*flags,'-Wall','-Wextra','-static','-Wl,--no-insert-timestamp,--stack,16777216','-Iout/e14','-Iengine/v01','-IE13','-IE14',src,'-o',out/(target+'.exe')],check=True)
 print(target,sha(out/(target+'.exe')))
compile14('new',['-march=native'])
if '--pilot' not in sys.argv:
 for name,flags in [('align',['-march=native','-falign-functions=64']),('scalar',['-DCORE_PORTABLE'])]:
    compile14(name,flags)
 for name,flags in [('bench',['-march=native']),('safe',['-DCORE_PORTABLE'])]:
    compile14(name,flags,root14/'bench.cpp')
