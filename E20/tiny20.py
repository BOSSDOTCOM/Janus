"""Exhaustive exact case construction without a teacher, predictions or a competitive game."""
from util20 import *
import itertools,zlib
folder=R/'verification/ending'
dest=O/'ending'
def solve():
    pin(0);dest.mkdir(exist_ok=True,parents=True)
    produce=dest/'graph.exe';verify=dest/'check.exe'
    t=clock()
    x=build('E20/tiny20.cpp',produce,portable=True)
    y=build('E20/tinycheck20.cpp',verify,portable=True)
    a=sp.check_output([produce])
    assert len(a)==1572864
    f=dest/'proof';f.write_bytes(a)
    r=sp.check_output([verify,f],text=True).splitlines()
    print(r,round(clock()-t,2),flush=True)
    # A plausible but false winning rank must be rejected by the independent recurrence.
    b=bytearray(a);j=b.index(7);b[j]=9
    g=dest/'mutant';g.write_bytes(b)
    put(folder/'proof.z',zlib.compress(a,7))
    previous=obj(folder/'receipt.json')
    assert previous['generator']==x and previous['checker']==y and previous['states']==r and previous['sha']==sha(f)
    assert previous['defect']['index']==j and previous['defect']['returncode']!=0
    graceful=dest/'rejectProof.exe'
    tag=build('E20/tinycheck20.cpp',graceful,'-DREPORT_BAD_CERTIFICATE',portable=True)
    assert sp.check_output([graceful,f],text=True).splitlines()==r
    bad=sp.run([graceful,g],capture_output=True)
    assert bad.returncode==14 and b'invalid mate certificate' in bad.stderr
    put(folder/'recheck.json',dict(generator=x,checker=y,guard=tag,states=r,sha=sha(f),defect=dict(index=j,wrong=9,correct=7,returncode=14)))
def index(p,w,b):
    if p%8>3:p^=7;w^=7;b^=7
    return p*4096+w*64+b
def exclude():
    pin(0);t=clock()
    f=dest/'reject.exe'
    for name in ['roots','paths']:assert sha(O/(name+'.txt'))==obj('data/legacy.json')[name][1]
    # The only retained interface here is the little 0x88 position updater.
    header=(R/'alternate.cpp').read_text().split('    bool attacked() const{')[0]+'};\n'
    assert header.count('void apply(')==1
    dest.mkdir(exist_ok=True,parents=True)
    (dest/'grid20.h').write_bytes(header.encode())
    code=build('E20/tinyexclude.cpp',f,'-I'+str(dest),'-Wno-unused-function',portable=True)
    old=set()
    for u in (O/'roots.txt').read_text().splitlines():
        if sorted(c for c in u if c.isalpha()) not in [list('KPk'),list('Kkp')]:continue
        b=chess.Board(u+' w - - 0 1')
        if b.pieces(1,False):b=b.mirror()
        old.add(index(b.pawns.bit_length()-1,b.king(True),b.king(False)))
    history=dest/'excluded'
    with history.open('wb') as out:
        cmd=sp.Popen([f,O/'paths.txt'],stdin=sp.PIPE,stdout=out)
        try:
            files=sorted((R/'corpora').glob('*.z'))
            assert len(files)==33,len(files)
            for path in files:
                assert sha(path)==obj(path.with_suffix('.json'))['sha']
                cmd.stdin.write(zlib.decompress(path.read_bytes()))
        finally:
            cmd.stdin.close()
            assert cmd.wait()==0
    past=set(map(int,history.read_text().splitlines()))
    put(folder/'exclusions.json',dict(exe=code,layouts=sorted(past|old),paths=len(past),legacy=len(old)))
    print('Excluded',len(past|old),round(clock()-t,2),flush=True)

def proof():
    data=zlib.decompress((folder/'proof.z').read_bytes())
    assert hashlib.sha256(data).hexdigest()==obj(folder/'receipt.json')['sha']
    return data
def distance(q,data):
    if len(q.piece_map())<3 or q.knights|q.bishops:return 0
    kind=0 if q.pawns else 1 if q.rooks else 2
    other=q.pawns|q.rooks|q.queens
    ix=kind*524288+(not q.turn)*262144+4096*(other.bit_length()-1)+q.king(True)*64+q.king(False)
    assert data[ix]!=255
    return data[ix]
def fen(x,black):
    b=chess.Board.empty()
    b.set_piece_at(x>>12,chess.Piece(chess.PAWN,True))
    b.set_piece_at(x&63,chess.Piece(chess.KING,False))
    b.set_piece_at(x>>6&63,chess.Piece(chess.KING,True))
    b.turn=not black
    return b
def certify(b,data):
    assert b.is_valid()
    x=distance(b,data)
    children={}
    for m in sorted(b.legal_moves,key=lambda v:v.uci()):
        b.push(m);children[m.uci()]=distance(b,data);b.pop()
    if not children:w=int(b.is_check())
    elif b.turn:w=min([v+1 for v in children.values() if v] or [0])
    else:w=1+max(children.values()) if min(children.values()) else 0
    assert x==w
    return children
def plykey(x,side,m):
    s=chess.parse_square(m[2:4])
    if side:return (x&~63)|s
    return (x&~(63<<6))|(s<<6)
def pairs():
    pin(0);begin=clock()
    data=proof();blocked=set(obj(folder/'exclusions.json')['layouts'])
    options=defaultdict(list);t=Counter()
    for side in [0,1]:
        for p in range(8,56):
            if p%8>3:continue
            for w in range(64):
                for bl in range(64):
                    x=index(p,w,bl)
                    r=data[x+262144*side]
                    if r==255 or bool(r)==bool(side) or x in blocked:continue
                    b=fen(x,side)
                    if b.is_check():continue
                    y=certify(b,data)
                    best=[m for m,g in y.items() if bool(g)!=bool(side)]
                    if len(best)!=1:continue
                    m=best[0];mv=chess.Move.from_uci(m)
                    origin=bl if side else w
                    if mv.from_square!=origin or b.is_capture(mv):continue
                    t[f'eligible{side}']+=1
                    options[side,p,origin].append((x,m,y))
    choices=[]
    for g,v in options.items():
        for l,r in itertools.combinations(v,2):
            x,m,a=l;y,u,d=r
            if u==m or m not in d or u not in a:continue
            moved=[[x,plykey(x,g[0],m),plykey(x,g[0],u)],[y,plykey(y,g[0],m),plykey(y,g[0],u)]]
            z=set(moved[0]+moved[1])
            if len(z)!=6 or z&blocked:continue
            digest=hashlib.sha256(enc(['KPK/J20',g,x,m,y,u])).hexdigest()
            choices.append((digest,g,z,l,r))
            t[f'possible{g[0]}']+=1
    chosen=[];seen=set();taken=set();n=[0,0]
    for dg,g,z,left,right in sorted(choices):
        h=g[0]
        if g in seen or n[h]>=96 or taken&z:continue
        seen.add(g);taken.update(z);n[h]+=1
        moves=[left[1],right[1]]
        row=dict(group=g,hash=dg,moves=moves,roots=[])
        for x,m,children in [left,right]:
            b=fen(x,h);sub={}
            assert not b.is_check() and b.is_valid()
            for v in moves:
                b.push_uci(v)
                assert b.board_fen()==fen(plykey(x,h,v),1-h).board_fen()
                assert distance(b,data)==children[v] and v in children
                sub[v]=certify(b,data)
                b.pop()
            row['roots'].append(dict(fen=b.fen(),answer=m,all=children,replies=sub))
        chosen.append(row)
    t.update({'wtm':n[0],'btm':n[1]})
    put(folder/'pairs.json',dict(census=t,rows=chosen))
    print('exact sample',dict(t),round(clock()-begin,2),flush=True)
if __name__=='__main__':
    for cmd in sys.argv[1:]:globals()[cmd]()
