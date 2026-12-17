"""Post-result arithmetic challenge for the ten independently verified trees. No playing engine."""
from evidence20 import *
from formats import structrow
import grain20 as g
def run():
    guard(False);pin(0)
    parents=obj('verification/ending/pairs.json')['rows'][9]['roots']
    data=obj('results/endtrace.json')
    packed={};terms=[]
    # Verify that the trees are shallow and non-repeating by construction. Keep all visited edges.
    def descend(b,d,p):
        i=len(terms)
        terms.append(None)
        legal=list(b.legal_moves)
        assert p<8 and b.is_valid() and b.halfmove_clock<100
        if not legal or b.is_insufficient_material():
            assert not b.is_checkmate()
            terms[i]=({},-1)
        else:
            index=None
            if p==d+4 or p>=d and not b.is_check():
                index=packed.setdefault(structrow(b,0),len(packed))
                legal=[] if p==d+4 else [u for u in legal if u.promotion or b.is_capture(u)]
            children={}
            for m in legal:
                b.push(m)
                children[m.uci()]=descend(b,d,p+1)
                b.pop()
            terms[i]=(children,index)
        return i
    offsets=[]
    for row in data['pair9']:
        b=chess.Board(parents[row['context']]['fen'])
        j=descend(b,row['d'],0)
        assert len(terms)-j==row['total']
        offsets.append(j)
    stream=b''.join(packed)
    f=O/'pair9-input';f.write_bytes(stream)
    assert len(packed)==data['positions']
    qty,price=g.forecasts('f00','Neural',f,stream)
    backup=[None]*len(terms)
    for i in range(len(terms)-1,-1,-1):
        edges,key=terms[i]
        values=[[0]*5] if key==-1 else ([] if key is None else [qty[key]])
        for j in edges.values():values.append([-u for u in backup[j]])
        backup[i]=[max(c) for c in zip(*values,strict=True)]
        ff,c,z,r,_=backup[i]
        assert (g.nearest(ff),g.nearest(z))==(c,r)
    results=[]
    for row,j in zip(data['pair9'],offsets,strict=True):
        gaps={};best={}
        for t,tag in enumerate(['F','C','Z','R','D']):
            value={m:-backup[ii][t] for m,ii in terms[j][0].items()}
            if tag=='D':assert value==row['branch']
            gaps[tag]=value[row['answer']]-max(v for m,v in value.items() if m!=row['answer'])
            best[tag]=g.optimum(value)
        results.append(dict(context=row['context'],d=row['d'],gap=gaps,best=best))
    publish('endgrain.json',dict(price=price,inputs=sha(f),trees=results))
    print('Validated arithmetic for',len(terms),'nodes,',len(packed),'inputs')
if __name__=='__main__':run()
