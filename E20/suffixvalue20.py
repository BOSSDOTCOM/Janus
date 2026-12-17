"""Post-result local sensitivity. Exact legal tactical trees at real score events.
Use the immutable single-iteration engines only for verification of all first branches.
No duration, new game or analyst label is collected.
"""
from evidence20 import *
import static20 as st
import staticreport as sr
from short20 import insufficient
from contexts import One,View
from collections import Counter
from functools import lru_cache
movers=st.OBS
@lru_cache(None)
def history(a,index):
    return st.roots(a)[index]['path']
def samples():
    initial=[v for v in st.unpack_union() if v['a'] in ('test','rep') and v['producer'] in st.PLAY]
    rows=sr.common(sr.available(initial))
    # Include any high-budget triplets lost from the primary balanced sample.
    ids={(v['a'],v['i'],v['producer'],v['slot']) for v in rows}
    rows.extend(v for v in sr.common(sr.available(initial,1)) if (v['a'],v['i'],v['producer'],v['slot']) not in ids)
    assert len(ids)==3519
    return rows
def choices(b):
    if b.is_check():return list(b.legal_moves)
    return [u for u in b.legal_moves if u.promotion or b.is_capture(u)]
def key(b):
    return (b.pawns,b.knights,b.bishops,b.rooks,b.queens,b.kings,b.occupied_co[0],b.turn)
def branch(q,score,compare,cache):
    orig=history(q['a'],q['i'])
    p=len(q['pv'])
    path=orig+q['pv']
    b=board(path)
    assert b.fen()==q['fen'] and q['ply']==len(path)
    left=8-p
    assert (4<=p<=8) and q['slot']==(0 if p==4 else 2 if p==8 else 1)
    assert not left or not b.is_check()
    assert b.halfmove_clock<100 and not b.is_repetition(3) and not insufficient(b)
    hist=Counter()
    def static():
        k=key(b)
        if k not in cache:
            v=score.all(b)
            cache[k]=[v[k] for k in movers]
        return cache[k]
    def frame(rem):
        # Return exact backed values in current mover perspective and all candidates.
        hist['n']+=1
        if not any(b.legal_moves):
            if b.is_check():
                hist['mate']+=1
                return [8-rem-30000]*len(movers),{}
            hist['stalemate']+=1
            return [0]*len(movers),{}
        if b.halfmove_clock>=100 or insufficient(b) or b.is_repetition(3):
            hist['draw']+=1
            return [0]*len(movers),{}
        kids={}
        if not rem or not b.is_check():
            hist['read']+=1
            kids['.']=static()
        if rem:
            for move in choices(b):
                b.push(move)
                vals,_=frame(rem-1)
                kids[move.uci()]=[-v for v in vals]
                b.pop()
        return list(map(max,zip(*kids.values(),strict=True))),kids
    v,table=frame(left)
    assert table['.']==[q['scores']['f00'][k][0] for k in movers]
    assert b.fen()==q['fen'] and len(b.move_stack)==len(path)
    # At a nonchecked Q node, forcing exactly one capture/promotion as a full
    # move followed by q-1 has the very same continuation. No stand pat at its parent.
    for move,z in table.items():
        if move=='.':continue
        for k,w in zip(movers,z,strict=True):
            r=compare[k].search(path,1,only=move,q=left-1)
            ans=r['score']
            if abs(ans)>28000:ans-=p if ans>0 else -p
            assert r['pv'][0]==move and w==ans,(path,left,k,move,w,ans)
    for label in q['labels']:
        if label and label['noisy'] and left:
            assert label['first'] in table
    return dict(a=q['a'],i=q['i'],slot=q['slot'],producer=q['producer'],pv=q['pv'],left=left,
        labels=q['labels'],check=q['check'],branches=table,exact=v,counts=hist)
def target(a,n):
    return R/'verification/local'/f'{a}-{n:03d}.z'
def read(f):
    return json.loads(zlib.decompress(f.read_bytes()))
def build_all(force):
    g=groups(samples(),lambda v:(v['a'],v['i']//25*25))
    assert len(g)==16
    scored=View()
    index={}
    with ExitStack() as x:
        one={k:x.enter_context(One('f00',k)) for k in movers}
        for (a,n),data in sorted(g.items()):
            f=target(a,n)
            if force or not f.exists():
                vals=[]
                for root,z in groups(data,lambda q:q['i']).items():
                    cache={}
                    for row in z:vals.append(branch(row,scored,one,cache))
                assert len(vals)==len(data)
                put(f,zlib.compress(enc(vals),8))
            proof=read(f)
            check=lambda q:(q['a'],q['i'],q['producer'],q['slot'],q['pv'])
            assert sorted(map(check,data))==sorted(map(check,proof))
            sums=sum((Counter(q['counts']) for q in proof),Counter())
            rec=index[f.name]=dict(hash=sha(f),events=len(proof),nodes=sums,comparisons=sum((len(r['branches'])-1)*len(movers) for r in proof))
            print(f.name,rec['events'],rec['nodes']['n'],rec['comparisons'],flush=True)
    put('verification/local-values.json',dict(movers=movers,index=index))
    print('PASS tactical remainder',sum(z['events'] for z in index.values()),sum(z['nodes']['n'] for z in index.values()),
        sum(z['comparisons'] for z in index.values()),flush=True)
if __name__=='__main__':
    pin(0);guard(False)
    assert sys.argv[1:] in (['audit'],['rebuild'])
    build_all(sys.argv[1]=='rebuild')
