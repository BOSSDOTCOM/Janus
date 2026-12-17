"""Deterministic process tests on a standalone staged binary."""
from pathlib import Path
import sys,json,csv,random,shutil,tempfile,subprocess
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'lab'))
from observe import *
import chess.engine
def code(k):
 return chess.Move(k//512,k//8%64,(k%8)+1 if k%8 else None).uci()
def old(c,limit):
 c.set(Entries=1024,Tactical=1,Evaluation='Material',Schedule='Skip',Diagnostics='true')
 n=0
 for arm in ['test','replica']:
    positions={l.split('|')[1]:l.split('|')[3] for l in (root/f'E11/data/{arm}.txt').read_text().splitlines()}
    for method,name in [('15','Conditional'),('91','Strict')]:
        c.set(Memory=name)
        rows=[r for r in csv.DictReader(open(root/f'E11/raw/{arm}6.csv')) if r['m']==method]
        for row in rows[:limit]:
            a=c.query('startpos moves '+positions[row['game']],'depth 6')
            x=a['iters'][-1]
            assert x['pv']==[code(int(k)) for k in row['pv'].strip('.').split('.')],(a,row)
            assert x['n']==int(row['n']),(a,row)
            v=int(row['value'])
            assert x['score']==(v if abs(v)<29000 else (1 if v>0 else -1)*((30001-abs(v))//2))
            n+=1
 print('historical d6',n)
def run(file,limit):
 with Client(file) as c:
    c.set(Diagnostics='true')
    for pos in ['7k/6Q1/6K1/8/8/8/8/8 b - - 150 78','7k/5Q2/6K1/8/8/8/8/8 b - - 0 1',
                '4k3/P7/8/8/8/8/8/4K3 w - - 0 1','r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1',
                '4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1','4r1k1/8/8/3pP3/8/8/8/4K3 w - d6 0 1']:
        b=chess.Board(pos);r=c.query('fen '+pos,'depth 3');validate(b,r)
        if b.is_checkmate():assert r['iters'][0]['kind']=='mate'
        if b.is_stalemate():assert r['iters'][0]['score']==0
    r=c.query('fen 4k3/P7/8/8/8/8/8/4K3 w - - 0 1','searchmoves a7a8n depth 4')
    assert r['move']=='a7a8n'
    r=c.query('fen 7k/8/5KQ1/8/8/8/8/8 w - - 99 57','depth 3')
    assert (r['iters'][-1]['kind'],r['iters'][-1]['score'])==('mate',1)
    c.send('position startpos\nposition startpos moves e2e5\nposition fen broken\nsetoption name Tactical value 99\ngo depth 49')
    bad=c.until('bestmove')
    assert len(bad)==5 and bad[-1]=='bestmove 0000'
    c.send('go depth 1 searchmoves a2a3');assert c.until('bestmove')[-1]=='bestmove a2a3'
    c.send('go infinite\nisready');assert c.until('readyok')[-1]=='readyok'
    c.send('position startpos moves e2e4\ngo infinite searchmoves c7c5\nstop')
    assert c.until('bestmove')[-1].startswith('bestmove ')
    assert c.until('bestmove')[-1]=='bestmove c7c5'
    c.send('position fen 7k/6Q1/6K1/8/8/8/8/8 b - - 0 1\ngo infinite')
    c.until('info string report')
    assert c.ready()==['readyok']
    c.send('stop');assert c.until('bestmove')==['bestmove 0000']
    for n in [1,2,63,64,65,1000,9999]:
        r=c.query('startpos',f'nodes {n}');validate(chess.Board(),r)
        assert r['total']==n
    for k in [2,50]:
        r=c.query('startpos moves '+'g1f3 g8f6 f3g1 f6g8 '*k,'depth 4')
        assert r['total']==1 and r['iters'][0]['score']==0
    for d in [8,10,13]:
        c.set(Tactical=0)
        r=c.query('fen 8/8/8/8/8/4k3/7P/4K3 w - - 0 1',f'depth {d}')
        assert r['depth']==d
        print('deep',d,r['total'],r['move'])
    c.set(Tactical=4)
    r=c.query('fen 8/8/8/8/8/4k3/7R/4K3 w - - 99 65','depth 48')
    assert r['depth']==48 and r['iters'][-1]['score']==0
    old(c,limit)
    c.send('position startpos\ngo infinite')
 with chess.engine.SimpleEngine.popen_uci(str(file),timeout=5) as client:
    b=chess.Board()
    for i in range(25):
        r=client.play(b,chess.engine.Limit(nodes=4500),game=i//6)
        assert b.is_legal(r.move);b.push(r.move)
    client.ping()
 print('PASS client, legality, history, boundaries, stop and reset')
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as t:
    for name in ['janus-native','janus-x64']:
        f=Path(t)/(name+'.exe')
        shutil.copyfile(exe.with_name(name+'.exe'),f)
        print(name,sha(f),flush=True)
        run(f,48 if name=='janus-native' else 4)
