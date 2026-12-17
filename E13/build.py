"""Derive a private evaluator-only revision. Refuse any different engine input."""
from common import *
import shutil
src=base/'engine/v01'
out=exp.parent
out.mkdir(exist_ok=True,parents=True)
def derive():
 for name in ['uci.cpp','play.h']:
    raw=(src/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=={
        'uci.cpp':'0c5441ec1da36ab4b86c9b4288aff98c1bcc430aad33f3d0a6637badee10c637',
        'play.h':'feafc3e66555b01960695b38a9b7b467fb749b34081b076df9ff223c120e126b'}[name]
    s=raw.decode()
    if name=='uci.cpp':
        s=s.replace('if(name=="Entries")','if(name=="Model")c.model=number(val,0,12);\n    else if(name=="Entries")')
        s=s.replace('option name Entries','option name Model type spin default 7 min 0 max 12\\n"\n        "option name Entries')
    else:
        s=s.replace('int slots=','int model=7;\n    int slots=')
        s=s.replace('struct Evaluator {','#include "evaluation.h"\nstruct Evaluator {\n    int model;')
        s=s.replace('return positional?full::positional(b):evaluate(b);','return positional?science::value(b,model):evaluate(b);')
        s=s.replace('eval{j.config.positional}','eval{j.config.model,j.config.positional}')
    (out/name).write_bytes(s.encode())
def build(target='x',flags=['-O3','-march=native']):
 sp.run(['clang++','-std=gnu++20','-DMODEL_READY',*flags,'-Wall','-Wextra','-Wpedantic','-static','-Wl,--no-insert-timestamp,--stack,16777216','-I'+str(src),'-I'+str(home),out/'uci.cpp','-o',out/(target+'.exe')],check=True)
 print(target,sha(out/(target+'.exe')))
if __name__=='__main__':
 derive()
 build()
 if '--portable' in sys.argv:build('portable',['-O3','-DCORE_PORTABLE'])
