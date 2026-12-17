"""Bounded construction of a mixed capture and quiet move ranking in E8."""
import json,itertools
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'E8'
rules=[];code=[]
for sensor,threshold,guard in itertools.product(('cost','cover','swap'),(1,4,9,25),('always','deep')):
    i=50+len(rules)
    minimum=str(threshold) if guard=='always' else '(depth>=2?'+str(threshold)+':16384)'
    rules.append(dict(mode=i,test=sensor,minimum=threshold,when=guard))
    code.append(f"case {i}:return {{{('cost','cover','swap').index(sensor)},{minimum}}};")
(root/'admission.json').write_text(json.dumps(rules,indent=2))
(root/'admission.h').write_text('''struct Admit{int type,need;};
inline Admit plan(int mode,int depth){
    switch(mode){
    case 13:return {2,1};
    case 14:return {0,1};
    case 15:return {1,1};
    case 18:return {0,16384};
    case 19:return {0,0};
    '''+'\n    '.join(code)+'''
    default:return {-1,0};
    }
}
''')
