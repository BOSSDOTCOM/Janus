"""A fixed-effort, independent, fallible move comparison."""
from plan import *
from observe import sample,pin,chess
import chess.engine
sf=root/'out/sf/stockfish/stockfish-windows-x86-64-universal.exe'
def evaluate(engine,b,m=None):
 engine.configure({'Clear Hash':None})
 z=engine.analyse(b,chess.engine.Limit(nodes=20000),root_moves=[chess.Move.from_uci(m)] if m else None)
 return [z['pv'][0].uci(),z['score'].relative.score(mate_score=10000),z['depth'],z['nodes']]
def label(engine,b,moves):
 ref=evaluate(engine,b)
 labels={m:evaluate(engine,b,m) for m in sorted(moves|{ref[0]})}
 return dict(reference=ref,choices=labels)
if __name__=='__main__':
 pin(4)
 assert sha(sf).upper() in (root/'E12/host.txt').read_text()
 rows=[json.loads(l) for l in open(root/'E12/probes.jsonl')]
 with chess.engine.SimpleEngine.popen_uci(str(sf),timeout=15) as engine:
    print(engine.id)
    engine.configure({'Threads':1,'Hash':16})
    out={}
    for i in range(170,192):
        pos,b=sample(i)
        moves={t['pv'][0] for r in rows if r['i']==i for t in r['iters']}
        out[i]=label(engine,b,moves)
    with open(root/'E12/labels.json','x') as f:json.dump(out,f,indent=1)
