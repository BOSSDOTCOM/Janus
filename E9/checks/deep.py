"""D4 and D5 proof replay using the archived independent chess 1.11.2 reference.
Run from E9 after trial closure. Requires a fresh output name. No network.
"""
import csv,hashlib,json,sys,time
from collections import defaultdict
from pathlib import Path
assert __debug__
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
study=here.parent
base=study.parent
sys.path.insert(0,str(base/'E7/data'))
from reference import chess,key,evaluate
assert chess.__version__=='1.11.2'
assert Path(chess.__file__).resolve()==base/'E4/chess/chess-1.11.2/chess/__init__.py'
arms=('test','replica')
inputs=[study/'data'/f'{a}.txt' for a in arms]+[study/'raw'/f'{a}{d}.csv' for a in arms for d in (4,5)]
inputs.extend([study/'data/stress.txt',study/'raw/stress4.csv'])
inputs+=[here/'deep.py',Path(chess.__file__),base/'E7/data/reference.py']
def hashes():return {p.relative_to(base).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
def draw(b):return b.halfmove_clock>=100 or b.is_insufficient_material() or (b.halfmove_clock>=8 and b.is_repetition(3))
def checkpv(b,line,d,v):
    assert 0<len(line)<=d+1
    for i,k in enumerate(line):
        assert not draw(b)
        m=chess.Move(k//512,k//8%64,k%8+1 if k%8 else None)
        assert b.is_legal(m)
        assert i<d or b.is_check() or m.promotion or b.is_capture(m)
        b.push(m)
    if not any(b.generate_legal_moves()):score=len(line)-30000 if b.is_check() else 0
    elif draw(b):score=0
    else:
        assert len(line)==d+1 or (len(line)==d and not b.is_check())
        score=evaluate(b,0)
    assert v==(-score if len(line)%2 else score)
    for k in line:b.pop()
def evalfast(b):
    def material(turn):
        side=b.occupied_co[turn]
        return (100*(side&b.pawns).bit_count()+320*(side&b.knights).bit_count()+
                330*(side&b.bishops).bit_count()+500*(side&b.rooks).bit_count()+
                900*(side&b.queens).bit_count()+
                sum(b.attacks_mask(s).bit_count() for s in chess.scan_forward(side&(b.bishops|b.rooks|b.queens))))
    return material(b.turn)-material(not b.turn)
def neg(b,d,i,a,z):
    # Fail hard. Independent of native move generator, scoring, retry, storage, and all ordering data.
    global visits
    visits+=1
    if visits%8192==0 and time.process_time()>deadline:raise TimeoutError('CPU budget')
    if not any(b.generate_legal_moves()):return i-30000 if b.is_check() else 0
    if draw(b):return 0
    if i>d:return evalfast(b)
    if i==d and not b.is_check():
        a=max(a,evalfast(b))
        if a>=z:return z
        moves=list(b.generate_legal_captures())
        if b.pawns&b.occupied_co[b.turn]&(chess.BB_RANK_2|chess.BB_RANK_7):
            moves.extend(m for m in b.generate_legal_moves() if m.promotion and not b.is_capture(m))
    else:moves=list(b.generate_legal_moves())
    moves.sort(key=lambda m:(m.promotion or 0,b.piece_type_at(m.to_square) or 0,-(b.piece_type_at(m.from_square) or 0)),reverse=True)
    for m in moves:
        b.push(m)
        a=max(a,-neg(b,d,i+1,-z,-a))
        b.pop()
        if a>=z:return z
    return a
def verify(b,d,v,chosen):
    global visits
    visits=0
    for m in list(b.legal_moves):
        b.push(m)
        assert evalfast(b)==evaluate(b,0)
        witness=key(m) in chosen
        x=-neg(b,d,1,-v-1,-v+int(witness))
        assert (x==v if witness else x<=v),(b.fen(),d,m,v,x)
        b.pop()
    return visits
def sample(arm,d,log):
    rows=defaultdict(dict)
    with open(study/'raw'/f'{arm}{d}.csv') as f:
        for r in csv.DictReader(f):
            i=r['game']
            m=r['method']
            assert m not in rows[i] and int(r['d'])==d and int(r['eval'])==0 and int(r['qdepth'])==1
            rows[i][m]=r
    games=(study/'data'/f'{arm}.txt').read_text().splitlines()
    n=len(rows)
    assert n==len(games)==(64 if arm=='stress' else 256)
    policies=None
    lines=decisions=proofs=0
    for idx,hist in enumerate(games[:n]):
        _,id,fen,path=hist.split('|')
        by=rows.pop(id)
        if policies is None:policies=set(by)
        assert set(by)==policies
        v,={int(x['value']) for x in by.values()}
        chosen={int(x['key']) for x in by.values()}
        b=chess.Board()
        for token in path.split():b.push_uci(token)
        assert b.fen(en_passant='fen')==fen and not draw(b)
        legal=set(map(key,b.legal_moves))
        assert chosen<=legal
        pvs=set()
        for r in by.values():
            keys=tuple(map(int,r['pv'].strip('.').split('.')))
            assert keys[0]==int(r['key'])
            if keys not in pvs:checkpv(b,keys,d,v)
            pvs.add(keys)
        selected=idx<(6 if d==4 else 2)
        count=verify(b,d,v,chosen) if selected else 0
        assert b.fen(en_passant='fen')==fen and len(b.move_stack)==len(path.split())
        log.writerow([arm,d,idx,id,v,len(by),len(pvs),'.'.join(map(str,sorted(chosen))),len(legal),count])
        decisions+=len(by)
        lines+=len(pvs)
        proofs+=count
    assert not rows
    print(arm,d,n,'games',decisions,'decisions',lines,'distinct lines',proofs,'independent child visits',flush=True)
if __name__=='__main__':
    assert sys.argv[1].isidentifier()
    out=here/sys.argv[1]
    out.mkdir(exist_ok=False)
    start=time.process_time()
    deadline=start+(float(sys.argv[2]) if len(sys.argv)>2 else 120)
    before=hashes()
    (out/'inputs.json').write_text(json.dumps(before,indent=2)+'\n')
    with open(out/'proof.csv','x',newline='') as f:
        log=csv.writer(f)
        log.writerow('arm depth index id value decisions distinctLines selectedKeys legal proofVisits'.split())
        for a in arms:
            for d in [4,5]:
                sample(a,d,log)
                f.flush()
        sample('stress',4,log)
    assert hashes()==before
    print('PASS root line replay, threshold tests and unchanged inputs. CPU seconds',round(time.process_time()-start,3))
