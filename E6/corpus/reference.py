"""Emit E5-contract tactical records for native comparison, with no timers."""
from collections import Counter, defaultdict
from pathlib import Path
from population import chess, E5, normalized
from oracle import tactical, explicit

VALUES=[0,100,320,330,500,900,0]
TASKS=[('q2',2,-32000,32000),('q4',4,-32000,32000),('null',4,-1,0)]
SKIP=99999


def static(b):
    value=0
    for sq,p in b.piece_map().items():
        term=VALUES[p.piece_type]
        if p.piece_type in (chess.BISHOP,chess.ROOK,chess.QUEEN):
            term+=len(b.attacks(sq))
        value+=term if p.color==b.turn else -term
    return value


def key(m):
    code=' nbrq'.index(m.uci()[4]) if m.promotion else 0
    return ((m.from_square*64+m.to_square)*8)+code


def trace(board,depth,alpha,beta,visited):
    rows=[]
    def visit(b,ply,move,lo,hi):
        visited.add(normalized(b))
        legal=list(b.legal_moves)
        check=b.is_check()
        terminal=0 if legal else 1 if check else 2
        row=[move,ply,lo,hi,SKIP,None,0,terminal]
        rows.append(row)
        if terminal:
            row[5]=-30000+ply if check else 0
            return row[5]
        if ply==depth or not check:
            row[4]=static(b)
        if ply==depth:
            row[5]=row[4]
            return row[5]
        best=-32000 if check else row[4]
        if best>=hi:
            row[5:7]=[best,1]
            return best
        eligible=[]
        for candidate in legal:
            victim=chess.PAWN if b.is_en_passant(candidate) else b.piece_type_at(candidate.to_square)
            if victim or candidate.promotion or check:
                order=-(VALUES[victim or 0]+VALUES[candidate.promotion or 0])
                eligible.append((order,key(candidate),candidate))
        for _,k,m in sorted(eligible):
            child=b.copy(stack=False)
            child.push(m)
            result=-visit(child,ply+1,k,-hi,-max(lo,best))
            if result>best:best=result
            if best>=hi:
                row[6]=2
                break
        row[5]=best
        return best
    score=visit(board,0,-1,alpha,beta)
    return (score,len(rows),sum(t[6]!=0 for t in rows),sum(t[4]!=SKIP for t in rows)),rows


def generate():
    old=[tuple(map(int,row.split())) for row in (E5/'qexpected.txt').read_text().splitlines()]
    counts=Counter()
    union=defaultdict(set)
    output=[]
    arms=Counter()
    roots=Path('roots.txt').read_text().splitlines()
    assert roots[:96]==(E5/'roots.txt').read_text().splitlines()[:96]
    for i,line in enumerate(roots):
        split,stratum,gid,fen=line.split('|')
        arms[split]+=1
        b=chess.Board(fen)
        scores=[]
        store={}
        for n,(task,d,a,z) in enumerate(TASKS):
            header,rows=trace(b,d,a,z,union[split])
            assert header==tactical(b,store,d,a,z),(line,task,header)
            assert b.fen(en_passant="fen")==fen
            if split=='dev':assert header==old[3*i+n]
            if d==2:assert header[0]==explicit(b,2)
            counts[split,task]+=len(rows)
            scores.append(header[0])
            output.append(header)
            output.extend(rows)
        _,v,r=scores
        assert v<=r<=-1 or 0<=r<=v
    assert arms==dict(dev=96,test=96,natural=32,stress=16)
    print("roots",dict(arms))
    for s in arms:
        print(s, "q2 q4 null", *(counts[s,k] for k,_,_,_ in TASKS),"distinct positions",len(union[s]))
    for i,s in enumerate(arms):
        for t in list(arms)[i+1:]:
            print("overlap",s,t,len(union[s]&union[t]))
    print("visited nodes",sum(counts.values()),"headers",len(output)-sum(counts.values()))
    Path('trace.txt').write_bytes(''.join(' '.join(map(str,r))+'\n' for r in output).encode())


if __name__=='__main__':
    generate()
