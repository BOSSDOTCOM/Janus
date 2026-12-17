"""Independently check the strict-separation radii.
No python-chess for move generation. No Janus inference or solver routines.
Only the two KPK diagrams in exact case 9. Scores and thresholds favor Black.
"""
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
import sys,time,json
R=Path(__file__).resolve().parent
def load(f):return json.loads((R/f).read_bytes())
payload=(R/'fits/f00/Neural/model.jn').read_bytes()
assert len(payload)==98800 and sha256(payload[:-64]).hexdigest().encode()==payload[-64:]
weights=unpack_from('<49344h',payload,48)
base,=unpack_from('<i',payload,44)
@lru_cache(None)
def neural(w,k,p,black):
    # White pawn, white king, black king. Bits 3..5 select rank and bit 0 is the low file bit.
    total=8192*base
    for side,idx in enumerate(((p,320+w,704+k),(384+(p^56),704+(w^56),320+(k^56)))):
        for j in range(64):
            a=weights[49152+j]+weights[j+64*idx[0]]+weights[j+64*idx[1]]+weights[j+64*idx[2]]
            a=max(0,min(a,1024))
            total+=((a*a+64)>>7)*weights[49216+j+64*(side!=black)]
    q,tail=divmod(abs(total),65536)
    v=(q+(tail>=32768))*(1 if total>=0 else -1)
    assert abs(v)<25000
    return (v if black else -v)-100
def distance(u,v):return max(abs(u//8-v//8),abs(u%8-v%8))
steps=[tuple(j for j in range(64) if distance(i,j)==1) for i in range(64)]
def printed(s):
    w,k,p,black=s
    words=[]
    for y in range(7,-1,-1):
        out='';spaces=0
        for x in range(8*y,8*y+8):
            c='K' if x==w else 'k' if x==k else 'P' if x==p else None
            if c:
                if spaces:out+=str(spaces);spaces=0
                out+=c
            else:spaces+=1
        words.append(out+(str(spaces) if spaces else ''))
    return '/'.join(words)+(' b' if black else ' w')
def move(s):return 'g6'+chr(97+s%8)+str(1+s//8)
def prepare(context,d):
    # The white pawn starts on the d file. No terminal mates, repetition, EP or underpromotion
    # can affect these horizons. An available KxP leads to a fixed draw, including in q search.
    graph=[];index={}
    def store(op,args):
        k=op,args
        if k not in index:index[k]=len(graph);graph.append(k)
        return index[k]
    draw=store('draw',())
    @lru_cache(None)
    def add(w,k,p,b,left):
        assert distance(w,k)>1 and 11<=p<=35 and p%8==3
        threats=(p+7,p+9)
        if b:
            avail=[x for x in steps[k] if distance(w,x)>1 and x not in threats]
            if not avail:
                assert k not in threats
                return draw
            if left>0 or k in threats:
                choices=tuple(draw if x==p else add(w,x,p,False,left-1) for x in avail)
            else:
                choices=(store('read',(w,k,p,b)),)+((draw,) if p in avail else ())
        else:
            assert k not in threats
            avail=[x for x in steps[w] if distance(x,k)>1 and x!=p]
            pawn=[]
            if p+8 not in (k,w):
                pawn.append(p+8)
                if p==11 and p+16 not in (k,w):pawn.append(p+16)
            if not (avail or pawn):return draw
            if left>0:
                choices=tuple([add(x,k,p,True,left-1) for x in avail]+[add(w,k,x,True,left-1) for x in pawn])
            else:
                assert p<=35
                choices=(store('read',(w,k,p,b)),)
        return store('max' if b else 'min',choices)
    w=(14,50)[context]
    roots={move(i):add(w,i,11,False,d-1) for i in steps[46]}
    assert len(roots)==8
    return graph,roots
def basevalues(graph,edits=None):
    x=[]
    for op,a in graph:
        if op=='draw':v=0
        elif op=='read':
            v=neural(*a)
            if edits is not None:v=edits.get(printed(a),v)
        else:v=(max if op=='max' else min)(x[j] for j in a)
        x.append(v)
    return x
# Reduced ordered decision diagrams, by recursively splitting on the first board variable.
def possible(graph,roots,target,values,rad,t):
    triples=[(10**6,0,0),(10**6,1,1)];catalog={}
    def reduce(k,a,b):
        if a==b:return a
        v=k,a,b
        if v not in catalog:catalog[v]=len(triples);triples.append(v)
        return catalog[v]
    @lru_cache(None)
    def combine(a,b,mode):
        if a<2 and b<2:return int((a or b) if mode=='max' else ((a and b) if mode=='min' else (a and not b)))
        j,x,y=triples[a];k,p,q=triples[b]
        if j>k:x=y=a
        if k>j:p=q=b
        return reduce(min(j,k),combine(x,p,mode),combine(y,q,mode))
    @lru_cache(None)
    def descend(j):
        u=values[j];op,parts=graph[j]
        if op=='draw':return int(t<=0)
        if u-rad>=t:return 1
        if u+rad<t:return 0
        if op=='read':return reduce(j,0,1)
        v=int(op=='min')
        for child in parts:
            v=combine(v,descend(child),op)
            if v==int(op=='max'):break
        return v
    answer=descend(roots[target])
    for m,i in roots.items():
        if m!=target:answer=combine(answer,descend(i),'subtract')
    out=answer!=0,len(triples)
    descend.cache_clear();combine.cache_clear()
    return out
def main():
    start=time.monotonic()
    receipt=[]
    for claim,observation in zip(load('results/split.json'),load('results/endtrace.json')['pair9'],strict=True):
        w,d,answer=claim['context'],claim['d'],claim['answer']
        assert answer==('g6f6','g6f5')[w]
        graph,roots=prepare(w,d)
        values=basevalues(graph)
        assert {k:values[j] for k,j in roots.items()}==observation['branch']
        unique={printed(s):neural(*s) for tag,s in graph if tag=='read'}
        assert len(unique)==claim['distinct']
        alt=max(values[j]for k,j in roots.items() if k!=answer)
        hit=values[roots[answer]]
        m=claim['minimum']
        witness=claim['attempts'][-1]['cases'][-1]
        edits={k:n for k,v,n in witness['witness']}
        for k,v,n in witness['witness']:assert unique[k]==v and abs(n-v)<=m
        attempt=basevalues(graph,edits)
        assert {k:attempt[j] for k,j in roots.items()}==witness['solved']
        assert attempt[roots[answer]]>max(attempt[j] for k,j in roots.items() if k!=answer)
        # Exclude every integer threshold in the only possible interval at m-1.
        tests=[]
        if m:
            for t in range(alt-m+2,hit+m):
                feasible,n=possible(graph,roots,answer,values,m-1,t)
                assert not feasible
                tests.append([t,n])
        ok,n=possible(graph,roots,answer,values,m,witness['threshold'])
        assert ok
        # Path-specific changes do attain the independent-leaf bound. Do not share across root branches.
        h=max(0,(alt-hit+2)//2)
        plus=basevalues(graph,{k:v+h for k,v in unique.items()})
        minus=basevalues(graph,{k:v-h for k,v in unique.items()})
        assert plus[roots[answer]]>max(minus[j] for k,j in roots.items() if k!=answer)
        assert h==claim['lower']
        receipt.append(dict(context=w,depth=d,graph=len(graph),states=len(unique),radius=m,excluded=tests,verified=n,independent=h))
        assert time.monotonic()-start<80
    result=R/'results/splitcheck.json'
    raw=json.dumps(receipt,indent=1).encode()
    if result.exists():assert result.read_bytes()==raw
    else:
        with result.open('xb') as f:f.write(raw)
    print('PASS independent diagram legality, deployed arithmetic and score exclusions',len(receipt),sum(len(t['excluded'])for t in receipt),'thresholds at radius one below strict separation')
if __name__=='__main__':main()
