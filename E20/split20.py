"""Exact inverse of a small complete minimax decision with shared board variables. E20 review only."""
from evidence20 import *
from contexts import View
from functools import lru_cache
import time
# Integer leaves and internal values in Black's frame.
class Tree:
    def __init__(self,source,v):
        self.rows=[];self.moves={};self.ids={};self.leaves=[]
        self.data=source
        self.winner=source['answer']
        b=chess.Board(obj('verification/ending/pairs.json')['rows'][9]['roots'][source['context']]['fen'])
        assert not b.turn
        d=source['d']
        def walk(p):
            assert p<8
            moves=list(b.legal_moves)
            choices=[]
            if not moves or b.is_insufficient_material():
                assert not b.is_checkmate()
                choices.append(self.put(0,-1,()))
            else:
                if p==d+4 or p>=d and not b.is_check():
                    # No rights, EP or history input can affect a static answer.
                    state=(b.occupied_co[0],b.pawns,b.kings,b.queens,b.rooks,b.turn)
                    if state not in self.ids:
                        self.ids[state]=len(self.leaves)
                        self.leaves.append((b.board_fen()+(' w' if b.turn else ' b'),v.score('Neural',b)*(-1 if b.turn else 1)))
                    j=self.ids[state]
                    choices.append(self.put(self.leaves[j][1],j,()))
                    moves=[] if p==d+4 else [m for m in moves if b.is_capture(m) or m.promotion]
                for m in moves:
                    b.push(m);child=walk(p+1);b.pop()
                    choices.append(child)
                    if p==0:self.moves[m.uci()]=child
            if len(choices)==1:return choices[0]
            op=min if b.turn else max
            return self.put(op(self.rows[y][0] for y in choices),-2 if b.turn else -3,tuple(choices))
        self.root=walk(0)
        self.best=self.moves[self.winner];self.bad=[n for m,n in self.moves.items() if m!=self.winner]
        self.right=self.rows[self.best][0];self.alt=max(self.rows[n][0] for n in self.bad)
        self.bound=max(0,(self.alt-self.right)//2+1)
        assert {m:self.rows[x][0] for m,x in self.moves.items()}==source['branch']
    def put(self,v,k,c):
        self.rows.append((v,k,c))
        return len(self.rows)-1
    def backup(self,edits):
        table=[]
        for v,k,children in self.rows:
            if k==-1:value=0
            elif k>=0:value=edits.get(k,v)
            else:value=(min if k==-2 else max)(table[i] for i in children)
            table.append(value)
        return {m:table[i] for m,i in self.moves.items()}
    def support(self,k,at=None):
        at={} if at is None else at
        if k not in at:
            v,i,sub=self.rows[k]
            at[k]=set().union(*(self.support(s,at) for s in sub if self.rows[s][0]==v)) if sub else {i}
        return at[k]
class Bound(Exception):pass
def absorb(options,stop):
    if time.monotonic()>stop:raise Bound('time')
    options=sorted(set(options),key=lambda x:(x.bit_count(),x))
    if len(options)>30000:raise Bound('families')
    out=[]
    for y in options:
        if any(y&x==x for x in out):continue
        out.append(y)
        if len(out)>1024:raise Bound('width')
    return tuple(out)
def ask(tree,r,t,stop):
    # A minimal set of free bits set to True witnesses each possible way to meet the threshold.
    @lru_cache(None)
    def visit(i):
        score,tag,children=tree.rows[i]
        if score-r>=t:return (0,)
        if score+r<t:return ()
        if tag==-1:return (0,) if score>=t else ()
        if tag>=0:return (1<<tag,)
        if tag==-3:
            u=[]
            for j in children:
                a=visit(j)
                if a==(0,):return a
                u.extend(a)
            return absorb(u,stop)
        fam=(0,)
        for j in children:
            x=visit(j)
            if not x:return ()
            if len(x)*len(fam)>50000:raise Bound('product')
            fam=absorb((v|u for u in fam for v in x),stop)
        return fam
    good=visit(tree.best)
    if not good:return dict(threshold=t,good=0)
    # Check the rival formula directly with every minimal support.
    sizes=[]
    for w in good:
        def holds(i):
            score,tag,children=tree.rows[i]
            if score-r>=t:return True
            if score+r<t:return False
            if tag==-1:return score>=t
            if tag>=0:return bool(1<<tag & w)
            return (any if tag==-3 else all)(holds(j) for j in children)
        if not any(holds(i) for i in tree.bad):
            edits={}
            for j,(fen,v) in enumerate(tree.leaves):
                if v-r<t<=v+r:
                    score=t if w&(1<<j) else t-1
                    if (w&(1<<j)) and v>=t:score=v
                    if not w&(1<<j) and v<t:score=v
                    if score!=v:edits[j]=score
            real=tree.backup(edits)
            assert real[tree.winner]>=t and max(y for m,y in real.items() if m!=tree.winner)<t
            changes=[(tree.leaves[j][0],tree.leaves[j][1],value) for j,value in edits.items()]
            assert max((abs(v-u) for _,v,u in changes),default=0)<=r
            return dict(threshold=t,good=len(good),witness=changes,solved=real)
        sizes.append(w.bit_count())
    return dict(threshold=t,good=len(good),sizes=Counter(sizes))
def problem(tree,stop):
    support={m:[tree.leaves[q][0] if q>=0 else 'terminal' for q in sorted(tree.support(i))] for m,i in tree.moves.items() if tree.rows[i][0]==max(tree.alt,tree.right)}
    result=dict(context=tree.data['context'],d=tree.data['d'],answer=tree.winner,margin=tree.right-tree.alt,lower=tree.bound,
                support=support,distinct=len(tree.leaves),attempts=[])
    try:
        for r in range(tree.bound,65):
            cases=[]
            for t in range(tree.alt-r+1,tree.right+r+1):
                if time.monotonic()>stop:raise Bound('time')
                item=ask(tree,r,t,stop);cases.append(item)
                if 'witness'in item:break
            result['attempts'].append(dict(radius=r,cases=cases))
            if 'witness' in cases[-1]:
                result['minimum']=r
                return result
        result['reason']='64'
    except Bound as e:
        if str(e)=='time':raise
        result['reason']=str(e)
    return result
def compute():
    guard(False);pin(0)
    stop=time.monotonic()+80
    v=View();book=[]
    for source in obj('results/endtrace.json')['pair9']:
        tree=Tree(source,v)
        z=problem(tree,stop);book.append(z)
        print('D',z['d'],'context',z['context'],'necessary',z['lower'],'solved',z.get('minimum',z.get('reason')),flush=True)
    publish('split.json',book)
if __name__=='__main__':compute()
