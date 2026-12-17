"""Post-closure E6 diagnostic only. No measured timings or selectable policy."""
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import json

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent/"corpus"))
from reference import chess, VALUES, key, static, SKIP

LIMIT=40000
MODES=('original','value','sibling')


@dataclass
class Node:
    ply:int
    move:int
    terminal:int
    evaluation:int
    children:list
    value:int


class Limit(Exception):
    pass


def expand(b,work,ply=0,move=-1):
    if work['nodes']==LIMIT:raise Limit
    work['nodes']+=1
    legal=list(b.legal_moves)
    check=b.is_check()
    if not legal:
        return Node(ply,move,1 if check else 2,SKIP,[],-30000+ply if check else 0)
    stand=static(b) if ply==4 or not check else SKIP
    children=[]
    if ply<4:
        def rank(m):
            victim=chess.PAWN if b.is_en_passant(m) else b.piece_type_at(m.to_square)
            return -(VALUES[victim or 0]+VALUES[m.promotion or 0]),key(m)
        for m in sorted([m for m in legal if check or b.is_capture(m) or m.promotion],key=rank):
            child=b.copy(stack=False)
            child.push(m)
            children.append(expand(child,work,ply+1,key(m)))
    best=max([stand if stand!=SKIP else -32000]+[-c.value for c in children])
    assert best>-32000
    return Node(ply,move,0,stand,children,best)


def search(n,alpha,beta,mode,cost,hint=None,events=None,proofs=None):
    """The trace row records entry windows and semantic evaluation consumption."""
    row=[n.move,n.ply,alpha,beta,n.evaluation,None,0,n.terminal]
    if events is not None:events.append(row)
    cost['nodes']+=1
    cost['evals']+=int(n.evaluation!=SKIP)
    reply=None
    def finish(score,kind,visited_child=False):
        row[5:7]=score,kind
        cost['leaves']+=int(not visited_child)
        cost['standcuts']+=int(kind==1)
        cost['childcuts']+=int(kind==2)
        assert (score==n.value if alpha<score<beta else
                n.value<=score<=alpha or beta<=score<=n.value)
        return score,reply
    if n.terminal or n.ply==4:
        return finish(n.value,0)
    best=-32000 if n.evaluation==SKIP else n.evaluation
    if best>=beta:return finish(best,1)
    first_alpha=max(alpha,best)
    choices=n.children
    if mode=='value':
        choices=sorted(choices,key=lambda child:child.value)
    if mode=='sibling' and hint is not None:
        cost['offered']+=1
        if any(c.move==hint for c in choices):
            cost['valid']+=1
            cost['promoted']+=int(choices[0].move!=hint)
            choices=sorted(choices,key=lambda child:child.move!=hint)
    previous=None
    for rank,child in enumerate(choices,1):
        value,previous=search(child,-beta,-max(alpha,best),mode,cost,previous,events,proofs)
        best=max(best,-value)
        if best>=beta:
            reply=child.move
            if proofs is not None:
                assert mode=='original'
                proofs.append(compare(n,first_alpha,beta,rank))
            return finish(best,2,True)
    return finish(best,0,bool(choices))


def compare(n,alpha,beta,observed):
    # Every witness is priced as if tried first. Later children in the
    # observed run may have faced tighter windows. These are local costs.
    candidates=[]
    for rank,child in enumerate(n.children,1):
        if -child.value<beta:continue
        metrics=Counter()
        result,_=search(child,-beta,-alpha,'original',metrics)
        assert -result>=beta
        candidates.append(dict(key=child.move,rank=rank,value=-child.value,
                               nodes=metrics['nodes'],leaves=metrics['leaves'],evals=metrics['evals']))
    assert candidates and candidates[0]['rank']==observed
    most=max(candidates,key=lambda x:x['value'])
    cheap=min(candidates,key=lambda x:x['nodes'])
    return dict(ply=n.ply,incoming=n.move,alpha=alpha,beta=beta,eligible=len(n.children),
                witnesses=len(candidates),first=candidates[0],highest=most,cheapest=cheap)


def subset():
    stream=iter(Path('corpus/trace.txt').read_text().splitlines())
    selected=[]
    seen=Counter()
    for line in Path('corpus/roots.txt').read_text().splitlines():
        split,category,gid,fen=line.split('|')
        for mode in ('q2','q4','null'):
            header=list(map(int,next(stream).split()))
            entries=[list(map(int,next(stream).split())) for _ in range(header[1])]
            if split=='test' and mode=='q4' and seen[category]<3:
                seen[category]+=1
                selected.append((category,gid,fen,header,entries))
    assert not list(stream) and len(seen)==8 and set(seen.values())=={3}
    return selected


def run():
    results=[]
    for category,gid,fen,header,entries in subset():
        work=Counter()
        row=dict(category=category,gid=gid)
        results.append(row)
        try:
            root=expand(chess.Board(fen),work)
        except Limit:
            row['budget_stop']=work['nodes']
            continue
        row['expanded']=work['nodes']
        row['score']=root.value
        row['proofs']=[]
        for mode in MODES:
            counts=Counter()
            events=[]
            score,_=search(root,-32000,32000,mode,counts,events=events,
                           proofs=row['proofs'] if mode=='original' else None)
            assert score==root.value==header[0]
            if mode=='original':
                assert events==entries,(gid,'order')
                assert [counts['nodes'],counts['standcuts']+counts['childcuts'],counts['evals']]==header[1:]
                assert len(row['proofs'])==counts['childcuts']
            row[mode]=dict(counts)
    complete=[r for r in results if not r.get('budget_stop')]
    print('roots',len(complete),'stops',len(results)-len(complete),'expanded',sum(r['expanded'] for r in complete))
    for m in MODES:
        print(m,dict(sum((Counter(r[m]) for r in complete),Counter())))
        print('node deltas',dict(Counter('saved' if r[m]['nodes']<r['original']['nodes'] else
                                         'lost' if r[m]['nodes']>r['original']['nodes'] else
                                         'tied' for r in complete)))
    probes=[x for r in complete for x in r['proofs']]
    print('child cutoffs',len(probes),'multiple proofs',sum(x['witnesses']>1 for x in probes))
    for tag in ['first','highest','cheapest']:
        print(tag,'node sum, leaf sum, eval sum',[sum(x[tag][k] for x in probes) for k in ['nodes','leaves','evals']],
              'ranks',dict(Counter(x[tag]['rank'] for x in probes)))
    print('highest costs more',sum(x['highest']['nodes']>x['cheapest']['nodes'] for x in probes))
    print('strictly cheaper lower value',sum(x['highest']['nodes']>x['cheapest']['nodes'] and
                                             x['highest']['value']>x['cheapest']['value'] for x in probes))
    print(json.dumps(results,indent=2))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    run()
