"""Offline verification. Run from any directory with CPython 3.12 and Clang in PATH."""
from pathlib import Path
import argparse, csv, hashlib, io, json, platform, random, shutil, subprocess, sys, tarfile
from collections import Counter

here=Path(__file__).resolve().parent
janus=here.parent
local=here/'.local'
local.mkdir(exist_ok=True)
header=janus/'engine'/'board.h'
def sha(x): return hashlib.sha256(x).hexdigest()
def require(ok,*context):
    if not ok: raise AssertionError(context)
def log(*parts): print(*parts,flush=True)
def oracle():
    # Isolate and verify the original E4 offline archive. No package installation.
    source=janus/'E4'/'chess'/'chess-1.11.2.tar.gz'
    require(sha(source.read_bytes())=='a8b43e5678fdb3000695bdaa573117ad683761e5ca38e591c4826eba6d25bb39','upstream archive changed')
    pkg=local/'chess'
    pkg.mkdir(exist_ok=True)
    with tarfile.open(source) as t:
        module=t.extractfile('chess-1.11.2/chess/__init__.py').read()
    require(sha(module)=='1fde6a8e932508d14b31f6a584497b49c2969fc3c7cdc675347f819f0d667a5b','chess source changed')
    (pkg/'__init__.py').write_bytes(module)
    sys.path.insert(0,str(local))
    import chess
    require(Path(chess.__file__).resolve()==pkg/'__init__.py' and chess.__version__=='1.11.2','oracle identity')
    return chess

chess=oracle()
builds={
    'portable':['-O3','-DCORE_PORTABLE'],
    'native':['-O3','-march=native'],
    'ubsan':['-O1','-DCORE_PORTABLE','-fsanitize=undefined','-fsanitize-trap=all'],
    'asan':['-O1','-DCORE_PORTABLE','-fsanitize=address','-fno-omit-frame-pointer'],
}
def compile_test(source,mode,other=()):
    exe=local/(source+'-'+mode+('.exe' if sys.platform=='win32' else ''))
    cmd=['clang++','-std=c++20','-Wall','-Wextra',*builds[mode],*other,source+'.cpp','-o',str(exe)]
    result=subprocess.run(cmd,cwd=here,capture_output=True)
    if result.returncode:
        (local/(source+'-'+mode+'.error')).write_bytes(result.stdout+result.stderr)
        raise RuntimeError((cmd,result.stderr.decode(errors='replace')[:1000]))
    return exe
def run(exe,inputs=b''):
    p=subprocess.run([str(exe)],input=inputs,capture_output=True)
    require(p.returncode==0,exe.name,p.returncode,p.stdout[-400:],p.stderr[-1000:])
    return p.stdout.replace(b'\r\n',b'\n')

# Published positions plus small targeted regressions. Perft counts by first move
# come from python-chess, independently of the native aggregate constants.
def examples():
    return [
        ('start',4,chess.STARTING_FEN),
        ('kiwipete',3,'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1'),
        ('endgame',4,'8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1'),
        ('castle',3,'r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1'),
        ('promotion',3,'rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8'),
        ('middle',3,'r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10'),
        ('many',3,'R6R/3Q4/1Q4Q1/4Q3/2Q4Q/Q4Q2/pp1Q4/kBNN1KB1 w - - 1 1'),
        ('two_ep',3,'r3k2r/8/8/8/3pPp2/8/8/R3K1RR b KQkq e3 0 1'),
        ('many_promo',3,'n1n5/PPPk4/8/8/8/8/4Kppp/5N1N b - - 0 1'),
        ('ep_check',3,'8/7p/p5pb/4k3/P1pPn3/8/P5PP/1rB2RK1 b - d3 0 28'),
        ('double_check',2,'k3r3/8/8/8/1b6/8/8/4K3 w - - 0 1'),
        ('ep_illegal',2,'4k3/8/8/r4pPK/8/8/8/8 w - f6 0 1'),
        ('ep_legal',2,'4k3/8/8/3pP3/4K3/8/8/8 w - d6 0 2'),
        ('attacked_castle',2,'k4r2/8/8/8/8/8/8/4K2R w K - 0 1'),
        ('rook_capture',2,'r3k2r/1P6/8/8/8/8/8/4K3 w kq - 0 8'),
        ('pinned',2,'2k5/2n5/8/8/4K3/8/8/2R5 w - - 1 2'),
        ('mate',0,'7k/6Q1/6K1/8/8/8/8/8 b - - 0 1'),
        ('stale',0,'7k/5Q2/6K1/8/8/8/8/8 b - - 0 1'),
    ]
def count(b,d):
    if d==0:return 1
    if d==1:return b.legal_moves.count()
    n=0
    for m in b.legal_moves:
        b.push(m)
        n+=count(b,d-1)
        b.pop()
    return n
def fen(b):return b.fen(en_passant='fen')
def build_reference():
    stats=Counter()
    inputs=[];expected=[];divide=[]
    def emit(name,b,depth=0):
        before=fen(b)
        require(b.is_valid(),name,b.status(),before)
        inputs.append(str(depth)+' '+before)
        ep=b.ep_square if b.has_legal_en_passant() else -1
        attacks=[0,0]
        for sq in chess.scan_forward(b.occupied):
            attacks[0 if b.color_at(sq) else 1]|=b.attacks_mask(sq)
        data=[before,str(b.checkers_mask()),str(attacks[0]),str(attacks[1]),str(ep),str(int(b.is_insufficient_material()))]
        moves=list(b.legal_moves)
        for m in sorted(moves,key=lambda x:x.uci()):
            capture=b.is_capture(m)
            special=1 if b.is_en_passant(m) else 2 if b.is_castling(m) else 0
            victim=0 if special==1 else b.piece_type_at(m.to_square)-1 if capture else 6
            b.push(m)
            item=f'{m.uci()} {int(capture)} {special} {victim} '+fen(b)
            if depth:
                nodes=count(b,depth-1)
                item+=' '+str(nodes)
                divide.append(f'{name},{depth},{m.uci()},{nodes}')
            stats['moves']+=1
            stats['captures']+=capture
            stats['ep']+=special==1
            stats['castles']+=special==2
            stats['promotions']+=bool(m.promotion)
            stats['underpromotions']+=bool(m.promotion and m.promotion!=chess.QUEEN)
            data.append(item)
            b.pop()
        expected.append('|'.join(data))
        require(fen(b)==before,'reference restoration')
        stats['parents']+=1
        return moves
    for name,d,raw in examples():emit(name,chess.Board(raw),d)
    rng=random.Random(305717)
    for g in range(24):
        b=chess.Board()
        for ply in range(120):
            label=f'{g}-{ply}'
            moves=emit(label,b)
            if ply%8==0:
                other=emit(label+'-mirror',b.mirror())
                flipped={chess.Move(m.from_square^56,m.to_square^56,m.promotion) for m in moves}
                require(flipped==set(other),'mirror',label,fen(b))
                stats['mirror_pairs']+=1
            if b.is_game_over():break
            b.push(rng.choice(sorted(moves,key=lambda m:m.uci())))
    asbytes=lambda lines: ('\n'.join(lines)+'\n').encode()
    inp,ref,table=asbytes(inputs),asbytes(expected),asbytes(['position,depth,move,nodes']+divide)
    (local/'positions.in').write_bytes(inp)
    (local/'oracle.txt').write_bytes(ref)
    (local/'divide.csv').write_bytes(table)
    log('oracle',chess.__version__,dict(stats),'divide entries',len(divide),'positions',sha(inp),'answers',sha(ref))
    return inp,ref,table
def compare(exe,inp,ref):
    got=run(exe,inp)
    if got!=ref:
        rows=got.splitlines()
        expected=ref.splitlines()
        for i,(a,b) in enumerate(zip(rows,expected)):
            if a!=b:
                bad=set(a.split(b'|'))^set(b.split(b'|'))
                raise AssertionError((exe.name,inp.splitlines()[i],sorted(bad)[:10]))
        raise AssertionError((len(rows),len(expected)))
    log(exe.name,'PASS complete differential',sha(got))
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--modes',nargs='+',choices=list(builds),default=['native','portable','ubsan'])
    parser.add_argument('--reuse',action='store_true',help='Use locally regenerated reference after an interrupted build')
    parser.add_argument('--faults',action='store_true')
    parser.add_argument('--save-divide',action='store_true')
    a=parser.parse_args()
    log('header',sha(header.read_bytes()),'python',platform.python_version())
    log(subprocess.check_output(['clang++','--version'],text=True).splitlines()[0])
    if a.reuse:
        inp,ref,table=[(local/n).read_bytes() for n in ['positions.in','oracle.txt','divide.csv']]
    else:inp,ref,table=build_reference()
    if a.save_divide:(here/'divide.csv').write_bytes(table)
    if (here/'divide.csv').exists():require((here/'divide.csv').read_bytes().replace(b'\r\n',b'\n')==table,'divide drift')
    prior={}
    for mode in a.modes:
        for source in ['perft','rules','probe']:
            exe=compile_test(source,mode)
            if source=='probe':compare(exe,inp,ref)
            else:
                data=run(exe).decode()
                if source=='perft':
                    backend,_,data=data.partition('\n')
                    log(mode,backend)
                    if mode!='native':require(backend=='Backend portable','portable mode')
                if source not in prior:prior[source]=data;log(data.strip())
                else:require(prior[source]==data,'cross-build mismatch',mode,source)
        log(mode,'PASS perft, rules and differential')
    if a.faults:mutations()
    log('PASS requested kernel checks')
def mutations():
    code=header.read_text()
    for tag,old,new in [
        ('hash-side','term(768+b.side)','term(768)'),
        ('hash-promotion','piece_term(us,m.promo?m.promo:m.piece,m.to)','piece_term(us,m.piece,m.to)'),
        ('ep-pin','if(!(geometry::attackers(b,them,king,after)&~victim))','if(true)'),
        ('clock','z.full=b.full+us','z.full=b.full'),
        ('rights','b.rights&retain[s]&retain[t]','b.rights'),
        ('popped-frame','path.pop_back();','return;'),
        ('mate-priority','if(!has_legal(b))r=', 'if(!has_legal(b) && b.half<150)r='),
        ('known-checkers','Known ? supplied :','Known ? U(0) :'),
    ]:
        require(code.count(old)==1,'mutation',tag)
        (local/'fault.h').write_text(code.replace(old,new))
        source='perft' if tag in ['known-checkers','hash-promotion'] else 'rules'
        exe=compile_test(source,'portable',['-DJANUS_HEADER=".local/fault.h"'])
        proc=subprocess.run([str(exe)],capture_output=True)
        require(proc.returncode==1 and b'FAIL' in proc.stdout,'mutation survived',tag,proc.returncode)
        log('rejected',tag,proc.stdout.splitlines()[-1].decode())
if __name__=='__main__':main()
