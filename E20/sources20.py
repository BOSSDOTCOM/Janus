"""CPython 3.14 only, CC0 zstd prefixes already stored locally for E19.
SCRATCH outputs, unscored. The game assignment precedes board construction.
"""
from pathlib import Path
from compression.zstd import ZstdFile
from hashlib import sha256
from concurrent.futures import ProcessPoolExecutor
import json,time,re,sys,os
from collections import Counter
D=Path('out/e20/pool')
M=json.loads(Path('E19/selection.json').read_bytes())['sources']
def chunks(src):
 with ZstdFile(src) as f:
    buf=b''
    try:
        while x:=f.read1(262144):
            parts=(buf+x).split(b'[Event ')
            yield from parts[1:-1]
            buf=b'[Event '+parts[-1]
    except EOFError:pass # Ignore truncated game.
tag=re.compile(rb'^\[(Site|White|Black|WhiteElo|BlackElo|TimeControl|Termination|Result) "([^"]+)"\]',re.M)
strip=re.compile(rb'\{[^{}]*\}|;[^\n]*|\$\d+|\d+\.(?:\.\.)?|[!?]+')
def split(g):
 # Material for selection etc. never appears in the main training stream.
 n=int(g[:8],16)%1000
 if n<25:return 'val'
 if n<45:return 'games'
 if n<65:return 'diagnostic'
 if n<75:return 'switch'
 if n<155:return 'pilot'+str(n%2)
 return 'f%02d'%(int(g[8:16],16)%24)
def mine(m):
 start=time.perf_counter()
 f=Path('out/p19/sources')/m
 dst=D/m
 stamp=D/(m+'.json')
 if stamp.exists():
    result=json.loads(stamp.read_bytes())
    assert sha256(dst.read_bytes()).hexdigest()==result['raw']
    return result
 assert sha256(f.read_bytes()).hexdigest()==M[m]['sha256']
 counts=Counter();parts=Counter()
 tmp=D/(m+'.tmp')
 with tmp.open('wb') as out:
    for raw in chunks(f):
        counts['read']+=1
        if b'[FEN ' in raw or b'[Variant ' in raw:continue
        h,_,v=raw.replace(b'\r',b'').partition(b'\n\n')
        a=dict(tag.findall(h))
        if len(a)!=8 or a[b'Termination']!=b'Normal':continue
        r=a[b'Result']
        if r not in (b'1-0',b'0-1',b'1/2-1/2'):continue
        try:
            elo=(int(a[b'WhiteElo'])+int(a[b'BlackElo']))//2
            base=int(a[b'TimeControl'].split(b'+')[0])
        except ValueError:continue
        if base<60 or elo<1550 or v.count(b'. ')<11:continue
        q=re.fullmatch(rb'https?://lichess.org/([a-zA-Z0-9]{8})',a[b'Site'])
        if not q or a[b'White']==a[b'Black']:continue
        g=sha256(b'E5|'+q[1]).hexdigest()
        part=split(g)
        # Keep an interleaved monthly reservoir rather than the first N games.
        tokens=strip.sub(b' ',v).split()
        if len(tokens)<25 or len(tokens)>481 or tokens[-1]!=r or b'(' in v:continue
        try:score={b'1-0':1,b'0-1':-1,b'1/2-1/2':0}[r]
        except KeyError:continue
        white,black=(sha256(a[f]).hexdigest()[:24] for f in [b'White',b'Black'])
        out.write(f'{g} {part} {m} {white} {black} {elo} {score} '.encode()+b' '.join(tokens[:-1])+b'\n')
        parts[part]+=1
 tmp.replace(dst)
 assert counts['read']==M[m]['records']
 z=dict(month=m,bytes=M[m]['bytes'],url=M[m]['url'],source=M[m]['sha256'],raw=sha256(dst.read_bytes()).hexdigest(),read=counts['read'],n=sum(parts.values()),parts=parts,seconds=time.perf_counter()-start)
 stamp.write_bytes(json.dumps(z).encode())
 return z
if __name__=='__main__':
 D.mkdir(parents=True,exist_ok=True)
 with ProcessPoolExecutor(int(sys.argv[1])) as pool:
    for r in pool.map(mine,sys.argv[2:] or list(M)):
        print(r['month'],r['read'],r['n'],round(r['seconds'],2),flush=True)
