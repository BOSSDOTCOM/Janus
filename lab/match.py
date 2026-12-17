"""Run a frozen Fastchess match in recoverable blocks of at most 10 pairs."""
import json,sys,hashlib,subprocess as sp,os,time,random
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'out/ref12'))
import chess
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,z):
 data=json.dumps(z,indent=1).encode()
 if p.exists():assert p.read_bytes()==data,p
 else:p.write_bytes(data)
def run(cfg,target):
 import platform,ctypes
 if os.name=='nt':
    kernel=ctypes.windll.kernel32
    mask=sum(1<<int(i) for i in cfg['cpus'].split(','))
    if not kernel.SetProcessAffinityMask(ctypes.c_void_p(-1),ctypes.c_size_t(mask)):raise ctypes.WinError()
 target=Path(target).resolve(); target.mkdir(exist_ok=True,parents=True)
 book=json.loads((root/cfg['book']).read_text())['records_selected']
 indices=list(range(*cfg['slice']))
 random.Random(cfg['seed']).shuffle(indices)
 fc=root/cfg['manager']
 version=sp.check_output([fc,'--version'],text=True).strip()
 meta=dict(config=cfg,environment=platform.platform(),manager=version,order=indices,hashes={})
 for f in [fc,root/cfg['book'],*[root/e['cmd'] for e in cfg['players']]]:
    meta['hashes'][str(f.relative_to(root))]=sha(f)
 if 'pins' in cfg:
    for f,h in cfg['pins'].items():assert meta['hashes'][f]==h,f
 save(target/'run.json',meta)
 for k in range(0,len(indices),10):
    batch=target/f'b{k:03}';batch.mkdir(exist_ok=True)
    if (batch/'done').exists():
        assert sha(batch/'games.pgn')==(batch/'done').read_text()
        continue
    if (batch/'games.pgn').exists():raise RuntimeError('preserve partial block and audit before restarting')
    with (batch/'book.pgn').open('w') as z:
        for i in indices[k:k+10]:
            b=chess.Board()
            seq=book[i]['moves']
            print('[Event "Opening '+str(i)+'"]\n[Result "*"]\n\n'+b.variation_san([chess.Move.from_uci(m) for m in seq])+' *\n',file=z)
    args=[str(fc)]
    for e in cfg['players'][::(-1 if cfg.get('reverse',False)^(k//10%2==1) else 1)]:
        args+=['-engine','cmd='+str(root/e['cmd']),'name='+e['name'],*e['args']]
    args+=['-each',*cfg['limits'],'-openings','file=book.pgn','format=pgn','order=sequential','-games','2','-rounds',str(len(indices[k:k+10])),'-repeat','-concurrency',str(cfg.get('concurrency',1)),'-srand',str(cfg['seed']),'-pgnout','file=games.pgn','notation=san','nodes=true','timeleft=true','latency=true','-recover','-use-affinity',cfg['cpus']]
    save(batch/'args.json',args)
    t=time.monotonic()
    with (batch/'manager.log').open('xb') as z:
        sp.run(args,cwd=batch,stdout=z,stderr=sp.STDOUT,check=True,timeout=cfg.get('timeout',180))
    lines=(batch/'games.pgn').read_text().splitlines()
    assert len([l for l in lines if l.startswith('[Result ')])==2*min(10,len(indices)-k)
    (batch/'done').write_text(sha(batch/'games.pgn'))
    print(target.name,k,round(time.monotonic()-t,2),flush=True)
if __name__=='__main__':run(json.loads(Path(sys.argv[1]).read_text()),sys.argv[2])
