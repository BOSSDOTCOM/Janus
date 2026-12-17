def build(g):
    a,o,q,neg=g.AND,g.OR,g.XOR,g.NOT
    x=g.x
    gate=x[6]
    present=[o(x[i],x[i+1]) for i in (0,2,4)]
    eligible=[a(x[i+1],neg(q(x[i],gate))) for i in (0,2,4)]
    def beam(i):
        return o(eligible[i],a(neg(present[i]),eligible[2]))
    left,right=beam(0),beam(1)
    def redundant(y):
        return o(a(y,x[8]),a(y,neg(x[8])))
    outputs={'V':[redundant(a(neg(present[0]),present[2]))],
             'N':[present[0],a(neg(present[0]),present[2])],
             'F':[redundant(q(left,right)),a(left,right)]}
    edits=[(1,{2*j:v&1,2*j+1:v>>1}) for j in range(3) for v in range(4)]
    edits.extend([(a(present[0],present[2]),{0:0,1:0,4:x[0],5:x[1]}),
                  (1,{6:neg(gate)}),(1,{6:x[7]}),(1,{7:0}),(1,{7:1}),(1,{8:neg(x[8])})])
    return outputs,edits
