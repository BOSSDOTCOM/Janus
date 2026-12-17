"""Post-lock. Challenge novelty at played plies and diagnostic descendants.
Run after alternate20.rebuild. No classifier or analyst is consulted.
"""
from evidence20 import *
import chess.pgn,struct,itertools
from pathlib import Path
import statistics
def load():
    return obj('checks/protected-ledger.json'),obj('books/games.json')['records_selected']
def played():
    for f in sorted((R/'protected/games').glob('*/*/games.pgn')):
        with f.open(encoding='utf8') as stream:
            for slot in range(20):
                g=chess.pgn.read_game(stream)
                assert not g.errors
                yield (f.parent.parent.name,slot+2*int(f.parent.name[1:])),g
            assert chess.pgn.read_game(stream) is None
def appearance(fen):
    b=chess.Board(fen);d=b.piece_map()
    return min(tuple(sorted((k^x,p.color^bool(y),p.piece_type) for k,p in d.items())) for x,y in [(0,0),(7,0),(56,1),(63,1)])
def source(a,row):
    with (O/'mailbox'/a/'scored').open('rb') as f:
        f.seek(104*row);t=f.read(104)
    p=chess.Board(None)
    for v in struct.unpack_from('<32H',t)[:t[68]]:
        p.set_piece_at(v%64,chess.Piece(v//64%6+1,v<384))
    p.turn=not t[69]
    return p.fen()
def fit(i):return f'f{i:02}'
def quantify(series,marks):
    out={}
    for name in ('H','Additive'):
        z=[(v,m) for v,m in zip(series,marks,strict=True) if v['contrast']==name]
        by=defaultdict(list)
        for v,m in z:by[v['index']].append((v['point'],m))
        assert all(len(p)==2 for p in by.values()) and len(by)==4800
        subsets={}
        for attr in ['global8','own8','own','global']:
            pairs=defaultdict(list)
            for i,pair in by.items():
                flag=any(m[attr] for _,m in pair)
                pairs[str(flag)].append(sum(v for v,_ in pair)*.5)
            subsets[attr]={s:dict(n=len(p),score=mean(p)) for s,p in sorted(pairs.items())}
        out[name]=dict(subsets=subsets,worstOwn=mean(v['point']*int(not m['own']) for v,m in z),
                       worstGlobal=mean(v['point']*int(not m['global']) for v,m in z))
    return out
def test():
    guard(False);pin(0)
    t=clock()
    print('BEGIN',utc(),flush=True)
    ledger,book=load()
    union=json.loads(zlib.decompress((R/'measurement/score/rows.z').read_bytes()))
    scratch=O/'exposure'
    scratch.mkdir(exist_ok=True)
    prefix=(R/'sourcecheck.cpp').read_bytes().split(b'struct Table{')[0]
    assert b'using Bits=' in prefix and b'int main' not in prefix
    (scratch/'census.h').write_bytes(prefix)
    e=scratch/'exposure.exe'
    build('E20/exposure.cpp',e,'-Iout/e20/exposure',portable=True)
    for a in [fit(i) for i in range(24)]:
        h=obj(f'verification/mailbox/{a}.json')
        for k,v in [('scored','train'),('history','history')]:
            assert sha(O/'mailbox'/a/k)==h[v]
    base=scratch/'games.txt'
    with base.open('w',encoding='ascii') as f:
        for j,((key,g),v) in enumerate(zip(played(),ledger,strict=True)):
            assert key==(v['tag'],v['slot'])
            moves=[m.uci() for m in g.mainline_moves()]
            given=book[v['index']]['moves']
            assert moves[:len(given)]==given and len(moves)==v['plies']
            f.write(str(len(given))+' '+' '.join(moves)+'\n')
            if j%4800==4799:print(j+1,'games',round(clock()-t,3),flush=True)
        f.write('\n')
        for row in union:f.write(row['fen']+'\n')
    with base.open('rb') as f:
        lines=sp.check_output([e,O/'mailbox'],stdin=f,text=True).splitlines()
    n,m=map(int,lines[0].split())
    assert m==2870
    starts=list(map(int,lines[1].split()))
    assert len(starts)==19200 and sum(x!=0 for x in starts)==4*4654
    hits={};used=set()
    for line in lines[2:]:
        j,z,u,k,_,_=map(int,line.split())
        assert j not in hits and 0<=z<24
        hits[j]=(z,u,k);used.add(k)
    details=[];idx=0;marks=[];membership={};counter=Counter()
    with base.open(encoding='ascii') as f:
        for tag,v in zip(starts,ledger,strict=True):
            num,*path=f.readline().strip().split()
            a=int(v['fit'][1:]);given=int(num)
            leaf=dict(global8=tag!=0,own8=bool(tag&(1<<a)),own=0)
            leaf['global']=0
            if v['index'] in membership:assert membership[v['index']]==tag
            else:membership[v['index']]=tag
            assert v['index']//200==a
            for j in range(given,len(path)):
                if idx in hits:
                    assert j>given
                    fno,q,k=hits[idx]
                    seen=source(fit(fno),q)
                    b=board(path[:j])
                    assert appearance(b.fen())==appearance(seen)
                    leaf['global']+=1;leaf['own']+=int(fno==a)
                    same=seen.split()[:2]==b.fen().split()[:2]
                    details.append([v['tag'],v['slot'],j+1,fit(fno),q,fno==a,same])
                    counter['played']+=1;counter['own']+=int(fno==a);counter['ownExact']+=int(fno==a and same)
                idx+=1
            marks.append(leaf)
    assert idx==2100497
    diag=[]
    for j,z in enumerate(union):
        if j+idx not in hits:continue
        assert z['producer']!='root'
        fno,q,k=hits[j+idx];seen=source(fit(fno),q)
        assert appearance(z['fen'])==appearance(seen)
        diag.append([z['a'],z['i'],z['producer'],z['slot'],fit(fno),q,seen.split()[:2]==z['fen'].split()[:2]])
    assert len(diag)+len(details)==len(hits)
    report=dict(distinctPlacements=n,hitPlacements=len(used),events=counter,early8=Counter(x.bit_count() for x in membership.values()),
                diag=diag,subsets=quantify(ledger,marks))
    publish('contacts.z',details)
    publish('exposure.json',report)
    print('PASS',n,len(used),len(diag),counter,utc(),round(clock()-t,3),flush=True)
if __name__=='__main__':test()
