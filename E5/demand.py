"""Post hoc demand counts on the existing E5 trees only. No timing or change of search."""
from oracle import chess,static,move_key,VALUE
from collections import Counter,defaultdict
import csv,sys
views={k:(l,list(map(int,a.split(','))),int(ch)) for k,l,a,ch in (line.split('|') for line in open('positions.txt'))}
def walk(b,left,ply,alpha,beta,c):
    c['nodes']+=1
    legal,x,check=views[b.fen(en_passant='fen')]
    if left:c['generated_lists']+=1
    if not legal:return ply-30000 if check else 0
    if not left:
        c['evals']+=1
        return static(b,x)
    items=[]
    for u in legal.split(','):
        m=chess.Move.from_uci(u)
        if check or m.promotion or b.is_capture(m):
            victim=1 if b.is_en_passant(m) else b.piece_type_at(m.to_square)
            items.append((-(VALUE[victim or 0]+VALUE[m.promotion or 0]),move_key(m),m))
    c['items']+=len(items)
    best=-32000
    if not check:
        best=static(b,x)
        c['evals']+=1
        if best>=beta:
            c['cuts']+=1
            c['stand_cuts']+=1
            c['stand_items']+=len(items)
            c['stand_nonempty']+=bool(items)
            return best
    for _,_,m in sorted(items):
        b.push(m)
        c['searched']+=1
        best=max(best,-walk(b,left-1,ply+1,-beta,-max(alpha,best),c))
        b.pop()
        if best>=beta:
            c['cuts']+=1
            break
    return best
data=defaultdict(Counter)
expected=iter(open('qexpected.txt'))
for line in open('roots.txt'):
    split,group,ident,fen=line.strip().split('|')
    for task,left,a,h in [('q2',2,-32000,32000),('q4',4,-32000,32000),('null',4,-1,0)]:
        c=Counter()
        v=walk(chess.Board(fen),left,0,a,h,c)
        assert [v,c['nodes'],c['cuts'],c['evals']]==list(map(int,next(expected).split()))
        data[split,task].update(c)
out=csv.writer(sys.stdout,lineterminator='\n')
keys='nodes generated_lists items searched cuts evals stand_cuts stand_nonempty stand_items'.split()
out.writerow(['split','task']+keys)
for (s,t),c in data.items():out.writerow([s,t]+[c[k] for k in keys])
