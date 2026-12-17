"""Independent E8 D4 replay. Usage from Janus: python -B E8/external/verify.py run"""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import sys, csv, json, time
sys.dont_write_bytecode=True
home=Path(__file__).resolve().parent
e8=home.parent
root=e8.parent
sys.path.insert(0,str(root/'E7'/'data'))
from reference import chess, key, evaluate
if not __debug__ or chess.__version__!='1.11.2':raise RuntimeError("Expected archived chess 1.11.2 and enabled assertions")
assert Path(chess.__file__).resolve()==root/'E4'/'chess'/'chess-1.11.2'/'chess'/'__init__.py'
arms={'test':768,'replica':768,'balanced':256}
methods=set(range(20))|{62,64,72,100,101,102,103}
assert len(methods)==27
def position(arm):return e8/'data'/(arm+'.txt')
def output(arm):return e8/'raw'/(arm+'4.csv')
inputs=[position(a) for a in arms]+[output(a) for a in arms]+[e8/'Lock.md',e8/'confirm.py',e8/'develop.py',e8/'nominees.json',root/'E7'/'deepcheck.py',root/'E7'/'data'/'reference.py',Path(chess.__file__),Path(__file__)]
def hashes():return {p.resolve().relative_to(root).as_posix():sha256(p.read_bytes()).hexdigest() for p in inputs}
def elapsed():return time.process_time()-start
def budget():
    if elapsed()>=limit:raise TimeoutError("CPU budget")
def drawn(b):return b.halfmove_clock>=100 or b.is_insufficient_material() or (b.halfmove_clock>=8 and b.is_repetition(3))
def validate_pv(b,pv,value):
    assert 0<len(pv)<=5
    for ply,k in enumerate(pv):
        assert not drawn(b)
        m=chess.Move(k//512,(k//8)%64,(k%8+1) if k%8 else None)
        assert b.is_legal(m) and (ply<4 or b.is_check() or b.is_capture(m) or m.promotion)
        b.push(m)
    if not any(b.generate_legal_moves()):v=len(pv)-30000 if b.is_check() else 0
    elif drawn(b):v=0
    else:
        assert len(pv)==5 or len(pv)==4 and not b.is_check()
        v=evaluate(b,0)
    assert value==(-v if len(pv)%2 else v)
    for m in pv:b.pop()
def sample(arm,n,ledger):
    games=defaultdict(dict)
    with output(arm).open() as f:
        for row in csv.DictReader(f):
            gid=row['game']
            m=int(row['method'])
            assert m not in games[gid]
            assert (row['d'],row['eval'],row['pvs'])==('4','0','0')
            games[gid][m]=row
    lines=position(arm).read_text().splitlines()
    assert len(games)==len(lines)==n
    severe=0
    scheduled=[]
    for index,line in enumerate(lines):
        group,gid,fen,h=line.split('|')
        records=games.pop(gid)
        assert set(records)==methods
        assert {r['group'] for r in records.values()}=={group}
        score,={int(r['value']) for r in records.values()}
        keys={int(r['key']) for r in records.values()}
        b=chess.Board()
        for move in h.split():b.push_uci(move)
        assert b.fen(en_passant='fen')==fen and not drawn(b)
        legal={key(m) for m in b.legal_moves}
        assert keys<=legal,(arm,gid,keys-legal)
        pvset=set()
        for r in records.values():
            pv=tuple(map(int,r['pv'].strip('.').split('.')))
            assert pv[0]==int(r['key'])
            if pv not in pvset:validate_pv(b,pv,score)
            pvset.add(pv)
        assert b.fen(en_passant='fen')==fen
        hard,plain=int(records[1]['n']),int(records[0]['n'])
        bad=hard>=2*plain and hard-plain>=5000
        severe+=int(bad)
        selected=index<8 or bad and severe<=3
        ranked=severe if bad else 0
        if selected:scheduled.append((arm,index,group,gid,score,keys,b,ranked))
        ledger.writerow((arm,index,group,gid,score,len(records),'.'.join(map(str,sorted(keys))),len(legal),len(pvset),plain,hard,ranked,int(selected)))
    assert not games
    print(arm,n,'roots, severe',severe,'scheduled',len(scheduled),flush=True)
    return scheduled
def fast_eval(b):
    # Bit counts and raw attack masks give E7's mobility + material value.
    def score(color):
        a=b.occupied_co[color]
        return (100*(a&b.pawns).bit_count()+320*(a&b.knights).bit_count()+
                330*(a&b.bishops).bit_count()+500*(a&b.rooks).bit_count()+
                900*(a&b.queens).bit_count()+
                sum(b.attacks_mask(s).bit_count() for s in chess.scan_forward(a&(b.bishops|b.rooks|b.queens))))
    return score(b.turn)-score(not b.turn)
def ab(b,ply,lo,hi):
    global count
    count+=1
    if count%2048==0:budget()
    if not any(b.generate_legal_moves()):return ply-30000 if b.is_check() else 0
    if drawn(b):return 0
    if ply==5:return fast_eval(b)
    if ply==4 and not b.is_check():
        lo=max(lo,fast_eval(b))
        if lo>=hi:return hi
        moves=list(b.generate_legal_captures())
        if b.pawns&b.occupied_co[b.turn]&(chess.BB_RANK_7 if b.turn else chess.BB_RANK_2):
            moves.extend(m for m in b.generate_legal_moves() if m.promotion and not b.is_capture(m))
    else:moves=list(b.generate_legal_moves())
    moves.sort(key=lambda m:(m.promotion or 0,b.piece_type_at(m.to_square) or 0),reverse=True)
    for m in moves:
        b.push(m)
        lo=max(lo,-ab(b,ply+1,-hi,-lo))
        b.pop()
        if lo>=hi:return hi
    return lo
def certify(row,proof):
    global count
    arm,index,group,gid,v,keys,b,ranked=row
    count=0
    before=b.fen(en_passant='fen')
    legal=list(b.legal_moves)
    for m in legal:
        b.push(m)
        assert fast_eval(b)==evaluate(b,0)
        chosen=key(m) in keys
        result=-ab(b,1,-v-1,-v+int(chosen))
        b.pop()
        assert result==v if chosen else result<=v,(gid,m,v,result)
    assert b.fen(en_passant='fen')==before
    proof.writerow([arm,index,group,gid,ranked,v,'.'.join(map(str,sorted(keys))),len(legal),count])
    print(arm,index,gid,v,len(keys),'visits',count,flush=True)
def main():
    global start,limit
    start=time.process_time()
    assert sys.argv[1].isidentifier()
    limit=float(sys.argv[2]) if len(sys.argv)>2 else 57
    dest=home/sys.argv[1]
    dest.mkdir(exist_ok=False)
    files=hashes()
    (dest/'inputs.json').write_text(json.dumps(dict(python=sys.version,chess=chess.__version__,files=files),indent=2)+'\n')
    scheduled=[]
    with (dest/'all.csv').open('w',newline='') as f:
        ledger=csv.writer(f)
        ledger.writerow('arm index group game value methods keys legal uniquePVs plain hard severeRank selected'.split())
        for arm,n in arms.items():scheduled+=sample(arm,n,ledger)
    with (dest/'proof.csv').open('w',newline='') as f:
        proof=csv.writer(f)
        proof.writerow('arm index group game severeRank value keys legal visits'.split())
        for row in scheduled:
            budget()
            certify(row,proof)
            f.flush()
    assert hashes()==files
    (dest/'complete.txt').write_text(f'PASS {len(scheduled)} deep checks, {sum(arms.values())*len(methods)} root decisions and PVs, inputs unchanged\n')
    print('PASS consumed CPU seconds',round(elapsed(),3))
if __name__=='__main__':main()
