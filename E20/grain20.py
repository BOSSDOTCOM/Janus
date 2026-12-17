"""Recover score grain and parameter effects on complete trees only.
D=deployed, Z=unrounded integer head, R=integer after rounding Z as a whole,
F=raw float estimate returned by the reference probe, C=rounded F as a whole.
"""
import short20 as trees
import formats
import struct
from evidence20 import *
roles=('Neural','MatchedLinear','Additive')
def nearest(x):return int(math.copysign(math.floor(abs(x)+.5),x))
def reducecell(cell,terms,table):
    # No arithmetic averaging or truncation during the backup.
    candidates=[[-u for u in table[j]] for j in cell['edges'].values()]
    if terms is not None:candidates.append(terms)
    ch=[max(col) for col in zip(*candidates,strict=True)]
    assert nearest(ch[0])==ch[1] and nearest(ch[2])==ch[3]
    return ch
def bake(tree,root):
    from formats import structrow
    b=board(root);stream=bytearray();lookup={}
    def visit(i):
        cell=tree[i]
        if cell['kind'] in ('limit','stand'):
            entry=structrow(b,0)
            if entry not in lookup:
                lookup[entry]=len(lookup)
                stream.extend(entry)
            cell['row']=lookup[entry]
        for m,j in cell['edges'].items():
            b.push_uci(m);visit(j);b.pop()
    visit(0)
    return stream
def rawhead(view,row):
    # Rebuild from serialized inputs only, using exact integer numerators.
    tup=struct.unpack('<32Hhh4B16h',row)
    mat,n,side=tup[33:36]
    xs=tup[:n];assert len(xs)==n
    ids=[xs,[((j+384)%768)^56 for j in xs]]
    assert view.b==1
    if isinstance(view,formats.LinearModel):
        total=64*mat+view.offset+sum(view.delta[x] for x in ids[side])
        if view.h:total+=sum(x*y for x,y in zip(tup[38:],view.w,strict=True))
        return total/64,nearest(total/64)
    base=view.intercept*8192
    for path,head in zip(ids[::1 if side==0 else -1],view.table[-2:],strict=True):
        blocks=[view.bias]+[view.table[j] for j in path]
        for v,g in zip(map(sum,zip(*blocks,strict=True)),head,strict=True):
            x=min(1024,max(v,0))
            base+=((x*x+64)//128)*g
    return mat+base/65536,mat+nearest(base/65536)
def forecasts(fit,k,src,stream):
    m=trees.file(fit,k)
    role=trees.contract()[k]['name']
    w,b=trees.families[role]
    dest=O/'grain-output'
    assert sha(O/'predict.exe')==trees.contract()['trainers']['predict.exe']
    sp.check_output([O/'predict.exe',src,m,m.parent/'reference.bin',str(w),str(b),dest])
    model=trees.model(m)
    qty=[];precision=[];offset=0
    for j,(y,q,u) in enumerate(struct.iter_unpack('<fii',dest.read_bytes())):
        assert u==0
        z,d=rawhead(model,stream[j*104:j*104+104])
        assert d==q and abs(y)<26000 and abs(z)<26000
        r=nearest(z)
        offset+=r!=q
        if r!=q:assert k=='Neural' and abs(z)%1==.5
        precision.append(abs(y-z))
        qty.append([y,nearest(y),z,r,q])
    assert len(stream)==104*len(qty)
    return qty,dict(precision=dist(precision),offset=offset,raw=sha(dest))
def optimum(scores):
    best=max(scores.values())
    return sorted(m for m,v in scores.items() if v==best)
def back(cells,solver,idx,qty,summary):
    gapMax=summary['precision']['high']
    table=[None]*len(cells)
    for i in range(len(cells)-1,-1,-1):
        cell=cells[i]
        s=cell['static']
        if s is None:terms=None
        elif 'row' in cell:
            terms=qty[cell['row']]
            assert terms[-1]==s[idx]
        else:
            assert cell['kind'] in ('draw','mate','stalemate')
            terms=[s[idx]]*5
        vals=table[i]=reducecell(cell,terms,table)
        assert vals[-1]==cell['values'][idx]
        assert abs(vals[0]-vals[2])<=gapMax
    plan=['F','C','Z','R','D']
    v={tag:{u:-table[j][r] for u,j in cells[0]['edges'].items()} for r,tag in enumerate(plan)}
    opt={tag:optimum(d) for tag,d in v.items()}
    for x,y in [('F','C'),('Z','R')]:
        assert set(opt[x])<=set(opt[y])
    assert opt['D']==sorted(cells[0]['opt'][idx])
    played=solver['pv'][0]
    assert played in opt['D']
    g=sorted(v['F'].values(),reverse=True)
    unique=len(g)>1 and g[0]-g[1]>2*gapMax
    if unique:assert opt['F']==opt['Z']
    penalty=lambda moves:g[0]-max(v['F'][m] for m in moves)
    assessment=dict(Qstrict=not set(opt['F']).intersection(opt['Z']),Dstrict=not set(opt['F']).intersection(opt['D']),
                Fextra=len(opt['C'])>len(opt['F']),Zextra=len(opt['R'])>len(opt['Z']),residualTie=opt['R']!=opt['D'],
                gap=g[0]-g[1] if len(g)>1 else None,insured=unique,bestPenalty=penalty(opt['D']),chosenPenalty=penalty([played]),
                worstPenalty=g[0]-min(v['F'][m] for m in opt['D']))
    return dict(**summary,assessment=assessment,chosen=played,values=dict(zip(plan,table[0])),opt=opt,moves=v)
def case(a,x,fit):
    i=x['i']
    trees.verify(a,i,x)
    history=trees.roots(a)[i]['path']
    cells=x['tree'];stream=bake(cells,history)
    src=O/'grain-input';src.write_bytes(stream)
    assert len(stream)//104==x['unique']
    out=dict(a=a,i=i,n=len(stream)//104,digest=sha(src),arms={})
    for k in roles:
        q,s=forecasts(fit,k,src,stream)
        out['arms'][k]=back(cells,x['solver'][k],x['names'].index(k),q,s)
    return out
def collect(dev):
    pin(0);guard(dev)
    assert nearest(-.5)==-1 and nearest(.5)==1 and nearest(-99.5)+100==0
    assert set(optimum(dict(x=5,y=4.9))) < set(optimum(dict(x=5,y=5)))
    assert set(optimum(dict(x=4.1,y=4.9))).isdisjoint(optimum(dict(x=5,y=4)))
    fit='pilot0' if dev else 'f00'
    plan={trees.DEVELOP:range(2)} if dev else trees.SHORT
    rows=[]
    for a,idx in plan.items():
        for i,x in zip(idx,trees.blocks.read(trees.name(a)),strict=True):
            assert x['i']==i
            u=case(a,x,fit)
            rows.append(u)
            print('PASS',a,i,u['n'],*(u['arms'][k]['assessment']['Dstrict'] for k in roles),flush=True)
    publish('grain.json',dict(fit=fit,cases=rows),dev)
if __name__=='__main__':collect('trial' in sys.argv)
