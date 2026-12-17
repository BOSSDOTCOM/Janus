"""Recompile every constant of the handwritten exact evaluator. No generated code in v01."""
from measure import *
import concurrent.futures
out=base/'out/e15'
src=base/'engine/v01'
def header(w):
 assert len(w)==18 and w[0]==1 and w[17]==0 and all(type(x)==int and abs(x-a)<=2*r for x,a,r in zip(w,prior,radius))
 # Map each signed row feature to the corresponding pre-specialized arithmetic.
 s=(root14/'fast.h').read_text()
 replacements={
  '100+6*r+29*':'100+W[2]*r+W[7]*',
  '-3*((!f':'+W[12]*((!f',
  '7*(r-1)*(r-1),5*':'W[10]*(r-1)*(r-1),W[3]*',
  '+18*(r>0)':'+W[4]*(r>0)',
  'fixed-13*bool(file&seen)-10*':'fixed+W[8]*bool(file&seen)+W[9]*',
  '+28*(bishops>=2)':'+W[6]*(bishops>=2)',
  'y-=16*':'y+=W[13]*',
  '(r>0))+3*':'(r>0))+W[15]*',
  'y+=6*std::popcount':'y-=W[14]*std::popcount',
  'return 2*std::popcount(x)+bool(x&zone);':'return W[1]*std::popcount(x)-W[16]*bool(x&zone);',
  'y+=2*std::popcount(x&~b.colors[C])+bool(x&zone);':'y+=W[5]*std::popcount(x&~b.colors[C])-W[16]*bool(x&zone);',
  '+26*!':'+W[11]*!',
  '// -18 gap constant':'// The constant 3*W[14]'
 }
 for a,t in replacements.items():
    assert s.count(a)==1,a
    s=s.replace(a,t)
 # Only the handwritten realization is eligible.
 s=s[:s.index('inline int synthesized14')]+s[s.index('template<int C,bool X>'):]
 s=s.replace('if constexpr(X)y+=synthesized14(C?__builtin_bswap64(a[1]|a[2]):a[1]|a[2]);','static_assert(!X);')
 return 'inline constexpr int W[18]={'+','.join(map(str,w))+'};\n'+s
def emit(folder,w):
 folder.mkdir(parents=True,exist_ok=True)
 u=(src/'uci.cpp').read_bytes()
 h=(src/'play.h').read_bytes().decode()
 assert sha(src/'uci.cpp')=='0c5441ec1da36ab4b86c9b4288aff98c1bcc430aad33f3d0a6637badee10c637'
 assert sha(src/'play.h')=='feafc3e66555b01960695b38a9b7b467fb749b34081b076df9ff223c120e126b'
 h=h.replace('struct Evaluator {','namespace learned {\n#include "weights.h"\n}\nstruct Evaluator {')
 h=h.replace('return positional?full::positional(b):evaluate(b);','return positional?learned::fast<false>(b):evaluate(b);')
 (folder/'weights.h').write_bytes(header(w).encode())
 (folder/'play.h').write_bytes(h.encode())
 (folder/'uci.cpp').write_bytes(u)
def compile_one(z):
 name,portable=z
 folder=out/name
 target=folder/('portable.exe' if portable else 'native.exe')
 sp.run(['clang++','-std=gnu++20','-O3','-DCORE_PORTABLE' if portable else '-march=native','-Wall','-Wextra','-static','-Wl,--no-insert-timestamp,--stack,16777216','-Iengine/v01',folder/'uci.cpp','-o',target],check=True)
 if not portable:
    dest=here/'bin'/f'{name}.exe';dest.parent.mkdir(exist_ok=True)
    if dest.exists():assert sha(dest)==sha(target)
    else:dest.write_bytes(target.read_bytes())
 return sha(target)
def build(models):
 for name,w in models.items():emit(out/name,w)
 jobs=[(m,p) for m in models for p in (False,True)]
 with concurrent.futures.ThreadPoolExecutor(4) as pool:
    hashes=list(pool.map(compile_one,jobs))
 put('builds.json',{name+('-portable' if p else ''):x for (name,p),x in zip(jobs,hashes)})
def witness(models):
 # All independent specializations in one score-only executable.
 s='#include "play.h"\nnamespace janus::play {\n'
 for name,w in models.items():s+='namespace '+name+' {\n'+header(w)+'\n}\n'
 s+='}\nusing namespace janus::play;\nint main(){janus::initialize();std::string s;while(std::getline(std::cin,s)){auto b=core::parse(s);'
 for name in models:s+='std::cout<<'+name+'::fast<false>(b)<<" ";'
 s+='std::cout<<"\\n";}}'
 (out/'witness.cpp').write_bytes(s.encode())
 for flag in ('-march=native','-DCORE_PORTABLE'):
    sp.run(['clang++','-std=gnu++20','-O3',flag,'-Iengine/v01',out/'witness.cpp','-o',out/('check'+flag[1:3]+'.exe')],check=True)
if __name__=='__main__':
 models=read('weights.json')
 build(models);witness(models)
