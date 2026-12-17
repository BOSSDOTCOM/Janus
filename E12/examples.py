"""Secondary diagnostic cases and preordered loss sample, no model selection."""
from reference import *
from report import gameset
from observe import Client,validate
def record(name,fen,moves=''):
 b=chess.Board(fen)
 for m in moves.split():b.push_uci(m)
 assert b.is_valid(),fen
 mates=[]
 for m in list(b.legal_moves):
    b.push(m)
    if b.is_checkmate():mates.append(m.uci())
    b.pop()
 must=list(b.legal_moves)
 exact=mates or ([must[0].uci()] if len(must)==1 else [])
 return name,'fen '+fen+(' moves '+moves if moves else ''),b,exact
def suite():
 yield record('mate before draw','7k/8/5KQ1/8/8/8/8/8 w - - 99 57')
 yield record('promotion race','8/P7/8/6k1/8/8/7p/2K5 w - - 0 1')
 yield record('rook ending','8/2r5/6k1/5p2/7P/1R6/5K2/8 w - - 4 42')
 yield record('forced defense','7k/8/6K1/8/8/8/8/7R b - - 1 39')
 yield record('repetition',chess.STARTING_FEN,'g1f3 g8f6 f3g1 f6g8 '*2)
 yield record('admission stress','r3k2r/pppqbppp/2npbn2/1B2p1B1/4P3/P2P3P/1PP2PP1/RN1QK1NR w KQkq - 5 8')
 yield record('underpromotion','8/k1P5/2K5/8/8/8/8/8 w - - 0 1')
 yield record('king safety','6k1/5ppp/8/8/2Q5/8/5PPP/6K1 w - - 0 1')
 yield record('pawn structure','2r3k1/pp3ppp/2p1p3/3pP3/3P4/2P5/PP3PPP/2R3K1 w - - 1 19')
 yield record('quiet development','r1bqk2r/ppp2ppp/2np1n2/2b1p3/2B1P3/2PP1N2/PP3PPP/RNBQK2R w KQkq - 0 6')
 yield record('material imbalance','2r3k1/5pp1/4p2p/2p5/8/3N1N2/5PPP/6K1 w - - 5 32')
 yield record('horizon','3q2k1/5ppp/8/3r4/8/2N5/4QPPP/4R1K1 w - - 0 20')
def scores(engine,b,m):
 engine.configure({'Clear Hash':None})
 z=engine.analyse(b,chess.engine.Limit(nodes=6000),root_moves=[m] if m else None)
 return [b.san(z['pv'][0]),z['score'].relative.score(mate_score=10000),z['depth']]
def review(engine):
 _,g=gameset(root/'E12/matches/primary')
 indices=[i for i,z in enumerate(g) if z['score']==0][:12]+[next(i for i,z in enumerate(g) if z['score']==1)]
 for i in indices:
    z=g[i];b=chess.Board()
    for p,u in enumerate(z['moves']):
        m=chess.Move.from_uci(u)
        if p>=z['start'] and b.turn==(z['white']=='Janus'):
            yield [i,p,b.fen(),scores(engine,b,None),scores(engine,b,m)]
        b.push(m)
if __name__=='__main__':
 pin(4)
 cases=[]
 with Client() as c:
    for name,pos,b,exact in suite():
        a=[]
        for t in [5,25,100]:
            r=c.query(pos,'movetime '+str(t));validate(b,r);a.append(r)
        cases.append(dict(name=name,pos=pos,fen=b.fen(),exact=exact,draw=b.is_repetition(3),runs=a))
 with chess.engine.SimpleEngine.popen_uci(str(sf),timeout=15) as e:
    e.configure({'Threads':1,'Hash':16})
    for case in cases:
        if not case['draw']:case.update(label(e,chess.Board(case['fen']),{z['move'] for z in case['runs']}))
    with open(root/'E12/cases.json','x') as f:json.dump(cases,f,indent=1)
    with open(root/'E12/review.jsonl','x') as f:
        for row in review(e):print(json.dumps(row),file=f,flush=True)
