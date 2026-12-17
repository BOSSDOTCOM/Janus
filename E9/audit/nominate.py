"""Independent model choice. No held-out rows enter training or development."""
from review import *
from json import loads
def cost(name,metric):
    out=Counter()
    for r in read(base/'survey'/f'{name}.csv'):
        out[int(r['method'])]+=int(r[metric])
    return out
def nominee():
    hand=list(range(18))+list(range(68,74))
    synth=list(range(44,68))
    def ranked(metric):
        s,t=(cost(label,metric) for label in ('train4','train5'))
        return sorted(synth,key=lambda m:(s[m]/s[0]+t[m]/t[0],m))
    b1=ranked('n')[0];b2=next(m for m in ranked('ns') if m!=b1)
    print('training',b1,b2,'by visits & structural ns')
    ns,n=cost('dev','ns'),cost('dev','n')
    top=set(sorted(hand,key=lambda m:(ns[m],m))[:5])
    top.update((0,1,8,17,min(hand,key=lambda m:(n[m],m))))
    extra={b1,b2,19}
    print('conventional set',sorted(top),'experimental',sorted(extra))
    best=[]
    for metric in ('ns','batch'):
        costs=Counter()
        for layout in range(2):
            f=raw/f'devtime{layout}.csv'
            arr=[r for r in read(f) if r['kind']=='grid']
            assert len(arr)==2*64*len(top|extra)
            assert set(int(r['method']) for r in arr)==top|extra
            for r in arr:costs[int(r['method'])]+=int(r[metric])
        key=lambda m:(costs[m],m)
        A=min(top,key=key);B=min(extra,key=key)
        win={'A':A,'B':B,'W':min(A,B,key=key)}
        print(metric,win,[(m,round(costs[m]/(4e6 if metric=='ns' else 32e6),5)) for m in sorted(costs,key=key)])
        best.append(win)
    obj=loads((base/'nominees.json').read_text())
    expected={k:obj[k] for k in ['A','B','W']}
    assert expected==best[0] and sorted(top)==obj['hand'] and sorted(extra)==sorted(obj['challengers'])
    return expected
if __name__=='__main__':nominee()
