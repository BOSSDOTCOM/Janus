"""Exploratory legal 2x2 interaction witnesses. Frozen controls and competitive endpoints untouched."""
from opinions20 import *
from itertools import combinations
def eligible(b):return {m.uci() for m in b.legal_moves if not m.promotion and not b.is_capture(m) and not b.is_castling(m) and not b.gives_check(m)}
def exclusive(b):
 return (b.turn,b.castling_rights,b.ep_square if b.has_legal_en_passant() else None,b.halfmove_clock)
def options(b):
 a=sorted(eligible(b))
 child={}
 for x in a:
    v=b.copy();v.push_uci(x);child[x]=v
 return child
def valid(cells):
 if len({exclusive(b) for b in cells})!=1:return False
 if any(b.is_game_over() or b.halfmove_clock>=100 or b.is_repetition(3) for b in cells):return False
 if len({b.board_fen() for b in cells})<4:return False
 coords=[list(rows(b,1)) for b in cells]
 for p in range(2):
    if sorted(coords[0][p]+coords[3][p])!=sorted(coords[1][p]+coords[2][p]):return False
 return True
def construct(b,gid):
 rng=random.Random('janus/2x2/v1/'+gid);attempts=0
 init=options(b)
 moves=list(combinations(init,2));rng.shuffle(moves)
 for x,y in moves[:16]:
    right=sorted(eligible(init[x])&eligible(init[y]))
    pairs=list(combinations(right,2));rng.shuffle(pairs)
    for u,v in pairs[:16]:
        cells=[];path=[];attempts+=1
        for m in [x,y]:
            for r in [u,v]:
                f=init[m].copy();f.push_uci(r)
                cells.append(f);path.append([m,r])
        if valid(cells):return path,attempts
 return [],attempts
def question(a,i,e):
 z=roots(a)[i];p=z['path'];g=z['game']
 path,n=construct(board(p),g)
 qs=[dict(path=x,op=[consult(e,p+x,budget) for budget in root_budgets(a,i)]) for x in path]
 return dict(i=i,a=a,g=g,n=n,qs=qs)
def checkcorn(a,i,v):
 z=roots(a)[i];p=z['path'];g=z['game']
 assert v['a']==a and v['g']==g and v['i']==i
 path,attempt=construct(board(p),g)
 assert path==[q['path'] for q in v['qs']] and attempt==v['n']
 for q in v['qs']:
    for budget,w in zip(root_budgets(a,i),q['op'],strict=True):
        verify_one(p+q['path'],budget,w)
def rectangle(a):return 'corner-'+a
def samplecases(j,a,e,lanes):
 ix=indices(a)
 for p in range(j*10,len(ix),10*lanes):
    blocks.execute(rectangle(a),f'{p:04}',ix[p:p+10],lambda i:question(a,i,e),lambda i,v:checkcorn(a,i,v))
    print('rectangle',a,p,utc(),flush=True)
def lane(j):
 pin(2+2*j)
 with Analyst(1) as e:
    for a in ORD:samplecases(j,a,e,5)
def run():
 authorized();pinned()
 with cf.ProcessPoolExecutor(5) as pool:list(pool.map(lane,range(5)))
def delta(y):
 a,b,c,d=y
 return a-b-c+d
def gaps(y):return y[0]-y[2],y[1]-y[3]
def swap(y,bound=1):
 a,b=gaps(y)
 if min(abs(a),abs(b))<bound or a*b>=0:return 0
 return 1 if a>0 else -1
def explain(net,states,turn):
 assert net.b==1 and net.w==64
 totals=Counter();terms=[]
 for p,h in enumerate(net.table[-2:]):
    inputs=[s[p if turn else 1-p] for s in states]
    for j,w in enumerate(h):
        xs=[s[j] for s in inputs];assert not delta(xs)
        raw=2*(xs[2]-xs[0])*(xs[1]-xs[0])
        assert delta([x*x for x in xs])==raw
        clip=[min(1024,max(0,x))**2 for x in xs]
        rounded=delta([(x+64)//128 for x in clip])
        tag='flat' if max(xs)<=0 or min(xs)>=1024 else 'inside' if min(xs)>=0 and max(xs)<=1024 else 'cross'
        exact=delta(clip)
        assert (tag!='flat' or not rounded) and (tag!='inside' or raw==exact)
        totals['unclipped']+=raw*w;totals['clipped']+=exact*w
        totals[tag]+=rounded*w;totals['round']+=rounded*w;totals[tag+'N']+=1
        if rounded:terms.append([p,j,w,xs,tag,rounded*w])
 return dict(raw=totals,strongest=sorted(terms,key=lambda x:-abs(x[-1]))[:6])
def derive(a,r,view):
 i=r['i'];p=roots(a)[i]['path']
 b=[board(p+q['path']) for q in r['qs']]
 if not b:return dict(i=i)
 assert valid(b)
 scores={};states=None
 for k in OBS:
    yp=[view.cache[k].run(u) for u in b]
    scores[k]=[v[0] for v in yp]
    if k=='Neural':states=[v[1] for v in yp]
 v=scores['MatchedLinear']
 assert not swap(v) and max(map(abs,v))<26000 and abs(delta(v))<=2
 exp=explain(view.cache['Neural'],states,b[0].turn)
 assert max(map(abs,scores['Neural']))<26000
 assert abs(exp['raw']['round']/65536-delta(scores['Neural']))<=2
 judge=[]
 for l,budget in enumerate(root_budgets(a,i)):
    d=[v['op'][l]['answer'] for v in r['qs']]
    if None in d:judge.append(None);continue
    quiet=all(not u.is_check() and not t['mate'] and abs(t['cp'])<=1500 and not ((m:=u.parse_uci(t['pv'][0])).promotion or u.is_capture(m)) for u,t in zip(b,d))
    judge.append(dict(scores=[x['cp'] for x in d],quiet=quiet,n=budget,mate=any(x['mate'] for x in d)))
 return dict(i=i,scores=scores,judge=judge,proof=exp)
def trial():
 pin(0);pinned()
 with Analyst(1) as e:samplecases(0,DEVELOP,e,1)
 view=View('pilot0')
 q=[derive(DEVELOP,r,view) for r in blocks.read(rectangle(DEVELOP))]
 print('trial',len(q),[delta(v['scores']['Neural']) if 'scores' in v else None for v in q])
 put('verification/rectangles.json',q)
if __name__=='__main__':globals()[sys.argv[1]]()
