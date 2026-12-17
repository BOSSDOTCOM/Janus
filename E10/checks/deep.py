"""Review E10 held-out answers without invoking the native code.
From E10, python -B checks/deep.py [raw-directory] > independent.csv.
Uses archived Python-chess and E9's independent threshold search.
"""
import csv
from collections import defaultdict,Counter
from pathlib import Path
import sys,time
assert __debug__
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parents[2]
path=base/'E10'
folder=path/(sys.argv[1] if len(sys.argv)>1 else 'raw')
sys.path.insert(0,str(base/'E9/checks'))
import importlib.util
spec=importlib.util.spec_from_file_location('threshold9',base/'E9/checks/deep.py')
oracle=importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)
chess=oracle.chess
key=oracle.key
assert chess.__version__=='1.11.2'
oracle.deadline=time.process_time()+120
def replay(b,moves,d,q,e,v):
    assert 0<len(moves)<=d+q
    for j,k in enumerate(moves):
        assert not oracle.draw(b)
        m=chess.Move(k>>9,(k>>3)&63,(k&7)+1 if k&7 else None)
        assert b.is_legal(m) and (j<d or b.is_check() or m.promotion or b.is_capture(m))
        b.push(m)
    if not any(b.legal_moves):
        expected=len(moves)-30000 if b.is_check() else 0
    elif oracle.draw(b):
        expected=0
    else:
        assert len(moves)==d+q or (d<=len(moves)<d+q and not b.is_check())
        expected=oracle.evaluate(b,int(e==1))
    assert (-expected if len(moves)%2 else expected)==v
    for _ in moves:b.pop()
def check(group,depth,tag='',ev=0):
    rows=defaultdict(dict)
    with (folder/(group+(tag or str(depth))+'.csv')).open() as stream:
        for r in csv.DictReader(stream):
            game=r['game']
            policy=(r['m'],r['slots'],r['arch'])
            assert int(r['d'])==depth and int(r['q'])==1 and int(r['ev'])==ev
            assert policy not in rows[game]
            rows[game][policy]=r
    histories=(path/'data'/(group+'.txt')).read_text().splitlines()
    n=len(rows)
    assert 0<n<=len(histories)
    expected=32 if group=='stress' or tag in ['ray','alt'] else (16 if tag else {4:128,5:128,6:32,7:6}[depth])
    assert n==expected
    policies=None
    for j,hist in enumerate(histories[:n]):
        _,game,fen,pathmoves=hist.split('|')
        b=chess.Board()
        for u in pathmoves.split():b.push_uci(u)
        assert b.fen(en_passant='fen')==fen and not oracle.draw(b)
        legal=set(map(key,b.legal_moves))
        by=rows.pop(game)
        if policies is None:policies=set(by)
        assert set(by)==policies
        v,={int(r['value']) for r in by.values()}
        chosen=set()
        lines=set()
        for r in by.values():
            order=tuple(map(int,r['pv'].strip('.').split('.')))
            assert order[0]==int(r['key']) and order[0] in legal
            chosen.add(order[0])
            if order not in lines:
                replay(b,order,depth,1,ev,v)
                lines.add(order)
        count=oracle.verify(b,depth,v,chosen) if not tag and j<{4:4,5:2}.get(depth,0) else 0
        assert b.fen(en_passant='fen')==fen and len(b.move_stack)==len(pathmoves.split())
        print(group+tag,depth,j,game,v,len(by),len(lines),len(legal),len(chosen),count,sep=',')
    assert not rows
if __name__=='__main__':
    print('arm,d,i,game,v,decisions,distinctLines,legalMoves,chosen,childVisits')
    for arm in ['test','replica']:
        for d in (4,5,6,7):
            check(arm,d)
        for tag,ev in [('alt',1),('ray',2),('style1',0),('style2',0),('style3',0),('grid',0)]:
            check(arm,5,tag,ev)
    check('stress',4)
