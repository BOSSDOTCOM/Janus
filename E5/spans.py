# Static spans only, including padding up to next demangled symbol.
from pathlib import Path
import re,csv,gzip,subprocess as sp
path=Path('transfer/game.asm.gz')
if not path.exists():
    path.write_bytes(gzip.compress(sp.check_output(['llvm-objdump','-d','--demangle','--no-show-raw-insn','transfer/game.exe']),mtime=0))
with open('code.csv','w',newline='') as out:
    wr=csv.writer(out)
    wr.writerow('image address span instructions pext popcnt conditional_jumps calls symbol'.split())
    for p in [Path('native.asm.gz'),path]:
        s=gzip.decompress(p.read_bytes()).decode()
        rows=list(re.finditer(r'^([0-9a-f]+) <(.+)>:\r?$',s,re.M))
        for a,b in zip(rows,rows[1:]):
            sec=s[a.end():b.start()]
            ops=re.findall(r'^\s*[0-9a-f]+:\s+(\w+)',sec,re.M)
            def n(k):return sum(o.startswith(k) for o in ops)
            wr.writerow([p.name,a[1],int(b[1],16)-int(a[1],16),len(ops),n('pext'),n('popcnt'),n('j')-n('jmp'),n('call'),a[2]])
