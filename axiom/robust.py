"""E8 finite ordering expressions. A small typed grammar for nonnegative exchange allowance."""
from pathlib import Path
import itertools,json
factors={'victim':'v','attacker':'a','minor':'(a==320||a==330?330:0)'}
guards={'all':'true','deep':'d>=2','leaf':'d==1','narrow':'w==1'}
rows=[]
for name,guard in itertools.product(factors,guards):
    for den in (2,6):
        rows.append({'id':20+len(rows),'feature':name,'guard':guard,'denominator':den,
          'code':f"({guards[guard]})?{factors[name]}/{den}:10"})
p=Path(__file__).resolve().parents[1]/'E8'
(p/'rules.json').write_text(json.dumps(rows,indent=2))
(p/'rules.h').write_text('inline int allowance(int m,int v,int a,int d,int w){\n switch(m){\n'+
    ''.join(f" case {r['id']}:return {r['code']};\n" for r in rows)+' default:return 0;\n }\n}\n')
