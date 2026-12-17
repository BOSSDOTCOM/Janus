"""Independent broad tree. All full replies, then a stand-pat-or-tactical ply or all evasions.
Tree nodes retain every edge. The UCI driver is used only after solving.
"""
from free20 import *
SHORT={**{a:range(8) for a in ORD},'exposed':range(2)}
def insufficient(b):
 if b.pawns|b.rooks|b.queens:return False
 if b.knights:return not b.bishops and b.knights.bit_count()==1
 return not (b.bishops&chess.BB_LIGHT_SQUARES and b.bishops&chess.BB_DARK_SQUARES)
def exhaustive(b,view):
 memo={};tree=[];hist=Counter()
 def walk(p):
    i=len(tree);node={};tree.append(node)
    moves=list(b.generate_legal_moves())
    static=None;kind='play'
    if not moves:
        mate=b.is_check()
        static=[p-30000 if mate else 0]*len(OBS)
        kind='mate' if mate else 'stalemate'
    elif b.halfmove_clock>=100 or insufficient(b) or b.is_repetition(3):
        static=[0]*len(OBS);moves=[];kind='draw'
    elif p==3 or (p==2 and not b.is_check()):
        key=(b.pawns,b.knights,b.bishops,b.rooks,b.queens,b.kings,b.occupied_co[0],b.turn)
        if key not in memo:memo[key]=[view.score(k,b) for k in OBS]
        static=memo[key]
        moves=[] if p==3 else [m for m in moves if m.promotion or b.is_capture(m)]
        kind='limit' if p==3 else 'stand'
    elif p==2:kind='evade'
    hist[kind]+=1
    edges={}
    for m in moves:
        b.push(m);edges[m.uci()]=walk(p+1);b.pop()
    policy={u:[-v for v in tree[j]['values']] for u,j in edges.items()}
    if static is not None:policy['.']=static
    values=list(map(max,zip(*policy.values(),strict=True)))
    opts=[[u for u,y in policy.items() if y[k]==w] for k,w in enumerate(values)]
    assert len(values)==len(OBS)
    node.update(values=values,kind=kind,static=static,edges=edges,opt=opts)
    return i
 assert walk(0)==0
 return dict(names=OBS,tree=tree,counts=hist,unique=len(memo))
def follow(nodes,pv,who):
 ix=0;sign=1;route=[]
 for u in pv:
    cell=nodes[ix]
    assert u in cell['opt'][who],(u,cell['opt'][who])
    ix=cell['edges'][u];sign=-sign
    route.append([u,ix,[sign*v for v in nodes[ix]['values']]])
 last=nodes[ix]
 assert '.' in last['opt'][who] and last['static'] is not None
 return dict(route=route,follow=[sign*v for v in last['static']])
def attach(p,rec,solvers):
 cells=rec['tree'];head=cells[0];cross={}
 for j,k in enumerate(OBS):
    e=solvers[k]
    q=e.search(p,2,q=1)
    w=follow(cells,q['pv'],j)
    assert w['follow'][j]==q['score']==head['values'][j]
    allroots={}
    for u,v in head['edges'].items():
        f=e.search(p,2,q=1,only=u)
        assert f['score']==-cells[v]['values'][j]
        allroots[u]=[f['score'],f['pv'],f['n']]
    assert {u for u,(s,_,_) in allroots.items() if s==q['score']}==set(head['opt'][j])
    cross[k]=dict(value=q['score'],pv=q['pv'],nodes=q['n'],forced=allroots,**w)
 rec['solver']=cross
def case(a,i,view,S):
 p=roots(a)[i]['path'];b=board(p)
 q=exhaustive(b,view)
 assert b==board(p)
 attach(p,q,S)
 q.update(a=a,i=i)
 return q
def name(a):return 'tree-'+a
def verify(a,i,r):
 assert a==r['a'] and i==r['i'] and r['names']==OBS
 cells=r['tree'];root=cells[0]
 indegree=[0]*len(cells)
 assert sum(r['counts'].values())==len(cells)
 for ix,c in enumerate(cells):
    for m,j in c['edges'].items():
        assert j>ix;indegree[j]+=1
    children=[[-v for v in cells[h]['values']] for h in c['edges'].values()]
    if c['static'] is not None:children.append(c['static'])
    assert [max(row) for row in zip(*children,strict=True)]==c['values']
 assert indegree==[0]+[1]*(len(cells)-1)
 for j,k in enumerate(OBS):
    s=r['solver'][k]
    assert s['value']==root['values'][j]==s['follow'][j]
    assert follow(cells,s['pv'],j)['follow']==s['follow']
    assert set(s['forced'])==set(root['edges'])
    assert {u for u,f in s['forced'].items() if f[0]==s['value']}==set(root['opt'][j])
def work(a,indices,fit,redo=False):
 t=clock()
 with ExitStack() as x:
    S={k:x.enter_context(One(fit,k)) for k in OBS}
    view=View(fit)
    for i in indices:
        section=f'{i:03}'
        if redo:
            row,=list(blocks.readblock(name(a),section))
            verify(a,i,row)
            assert case(a,i,view,S)==row
        else:
            blocks.execute(name(a),section,[i],lambda j:case(a,j,view,S),lambda j,r:verify(a,j,r))
        print('solved' if not redo else 'verified',a,i,round(clock()-t,2),flush=True)
def run():
 authorized();pin(0)
 for a,idx in SHORT.items():work(a,idx,DEMO)
def trial():
 pin(0)
 for redo in [False,True]:work(DEVELOP,[0,1],'pilot0',redo)
if __name__=='__main__':globals()[sys.argv[1]]()
