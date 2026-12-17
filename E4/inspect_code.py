"""Summarize static code footprints and differing compiler paths. No dynamic counts."""
import re,gzip,hashlib,csv,collections
from pathlib import Path
from predict import M
def blocks(f):
    s=gzip.decompress(Path(f+'.full.gz').read_bytes()).decode()
    return re.split(r'(?m)(?=^[a-f0-9]+ <.*>:$)',s)
rows=[]
for f in ('trial','cal'):
    for b in blocks(f):
        header=b.split('\n')[0]
        a=re.search(r'evaluate<(\d+), (\d+), false>',header)
        c=re.search(r'micro<(\d+)>',header)
        r=re.search(r'repair<(\d+), (\d+)>',header)
        if not (a or c or r):continue
        m=a or c or r
        name=('micro'+m[1]) if c else ('repair-' if r else '')+M[int(m[1])]
        k=m[2] if not c else '-'
        lines=re.findall(r'(?m)^([\da-f]+):\s+([\w.]+)(.*)$',b)
        if not lines:continue
        ops=collections.Counter(x[1] for x in lines)
        n=lambda key:sum(v for u,v in ops.items() if re.search(key,u))
        rows.append(dict(method=name,k=k,span_to_last=int(lines[-1][0],16)-int(lines[0][0],16),
            static=len(lines),jcc=n('^j(?!mp)'),cmov=n('cmov'),calls=n('call'),pext=n('pext'),
            shuffle=n('pshufb'),packed=n('^vp'),zmm=b.count('%zmm'),pop=n('popcnt'),scan=n('tzcnt|plzcnt'),
            stack=sum('(%rsp' in line for _,_,line in lines),mnemonic_sequence=hashlib.sha256(' '.join(op for _,op,_ in lines).encode()).hexdigest()))
with open('code.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for r in rows:
    if r['method'] in ('arithmetic','increment','conservative','exact','predict','compact','dense','shuffle','word','masked','vector','polynomial','micro0','micro12','micro13','micro16','micro18','micro19') and r['k']!='4':
        print(*list(r.values())[:-1])
groups=collections.defaultdict(list)
for r in rows:groups[r['mnemonic_sequence']].append((r['method'],r['k']))
print('Identical mnemonic streams',*[a for a in groups.values() if len(a)>1])
