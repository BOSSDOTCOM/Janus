"""Build the disconnected research notebook. No input from the network, current time or optimizer."""
from contexts import *
from free20 import OBS
from panel20 import ORD,roots
from evidence20 import guard
import chess.pgn
import blocks20 as blocks
import zlib
def key(dic,*names):
    return {k:dic[k] for k in names}
def stripped(x):
    """Only the selected masks needed by the charts. Full precision in the source records."""
    if isinstance(x,dict):return {k:stripped(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)):return [stripped(t) for t in x]
    if isinstance(x,float):return round(x,10)
    return x
def tag(p):return str(p.relative_to(R).as_posix())
def line(b,path):
    x=b.copy()
    for move in path:x.push_uci(move)
    return x.board_fen()
def bundle(v,b):
    arms={}
    hints={}
    for name,observations in v['advice'].items():
        o=observations[0]
        assert {a['pv'][0] for a in observations}=={o['pv'][0]}
        hints[name]=dict(move=o['pv'][0],cost=[x['ns'] for x in observations],n=o['n'])
    for name in ['H','Neural']:
        for src in ['none','H','Neural']:
            k=name+'-'+src
            x=v['final'][k]
            assert x['pv'] and x['score']==v['final'][name+'-none']['score']
            forced=v['forced'][name]
            y=key(x,'score','pv','n','first','cut','qc','hits','stand','evals','retries','tactical')
            y['cost']=[n for a,n in v['cost'] if a==k]
            y['firstScore']=forced[x['first']][0]
            y['end']=line(b,x['pv'])
            assert y['cost'] and y['firstScore']<=y['score']
            assert src=='none' or (hints[src]['move']==y['first'] and len(y['cost'])==len(hints[src]['cost']))
            y['ties']=sorted(m for m,s in forced.items() if s[0]==x['score'])
            arms[k]=y
    return dict(hints=hints,arms=arms,all=v['enumerated'])
def unrestricted(q,b):
    rows={}
    for k in OBS:
        x=q[k]
        out=rows[k]={}
        for j,item in x.items():
            first=item[0] if j=='T' else item
            leaf=first['iters'][-1] if first['iters'] else {}
            pv=leaf.get('pv') or [first['move']]
            if not b.is_game_over():
                assert first['move']==pv[0]
            out[j]=dict(move=first['move'],wall=first['wall'],score=leaf.get('score'),pv=pv,kind=leaf.get('kind'),d=leaf.get('d',0),
                        end=line(b,pv),n=first.get('total',leaf.get('n')))
            if j=='T':out[j]['repeats']=[v['move'] for v in item[1:]]
    return rows
def teachers(options):
    out={}
    for q in options:
        y={m:(key(z['answer'],'cp','mate','d','n') if z['answer'] else None) for m,z in q['force'].items()}
        out[q['n']]=dict(m=q['free']['best'],rank=y)
    return out
def cases(a,fit):
    series=[{v['i']:v for v in blocks.read(g)} for g in ('advice-'+a+'-0','opinions-'+a,'free-'+a)]
    advice,judgments,free=series
    assert set(advice)==set(judgments)==set(free)
    history=roots(a);view=View(fit)
    for i,r in sorted(advice.items()):
        p=history[i]
        b=board(p['path'])
        unrestricted_rows=unrestricted(free[i]['arms'],b)
        ref=teachers(judgments[i]['choice'])
        assert {obs['move'] for k in OBS for obs in unrestricted_rows[k].values()}<=ref[12000]['rank'].keys()
        yield dict(a=a,i=i,source=p['game'],sourceIndex=p['i'],group=p.get('kind',''),month=p.get('month',''),
                   path=p['path'],pair=p.get('moves'),fen=b.fen(),static=view.all(b),
                   cells={v['d']:bundle(v,b) for v in r['arms']},teacher=ref,free=unrestricted_rows)
def game(row,path):
    # Every block has 20 PGN games and the slot is zero-indexed within the full lane.
    z=row['slot']
    file=path/'games'/row['tag']/('b%03d'%(z//20*10))/'games.pgn'
    with file.open(encoding='utf8') as f:
        for j in range(z%20+1):q=chess.pgn.read_game(f)
    assert not q.errors
    white=row['white']
    score={'1-0':1,'0-1':0,'1/2-1/2':.5}[q.headers['Result']]
    assert (score if white else 1-score)==row['point']
    nodes=list(q.mainline())
    start=sum(r.comment=='book' for r in nodes)
    moves=[q.move.uci() for q in nodes]
    assert moves and len(moves)==row['plies']
    return dict(**key(row,'fit','index','tag','slot','point','white','reason'),path=tag(file),start=start,
                line=moves,end=q.end().board().board_fen(),marks=[r.comment for r in nodes],number=z%20+1)
def member(rows,p):
    w,d,l=[sum(x['point']==v for x in rows) for v in [1,.5,0]]
    slots=[(x['point']+y['point'])/2 for x,y in zip(rows[::2],rows[1::2],strict=True)]
    points=stats.fmean(slots)
    labels=[(x['index'],int(x['point']*2),int(y['point']*2)) if x['white'] else (x['index'],int(y['point']*2),int(x['point']*2)) for x,y in zip(rows[::2],rows[1::2])]
    assert len(set(x[0] for x in labels))==len(labels)
    return dict(score=points,wdl=[w,d,l],bins=[slots.count(k/4) for k in range(5)],points=sorted(labels),
                payload=p['digest'],file=p['file'],flags=sum(q['timeLoss'] for q in rows))
def games(dev):
    folder='qualification' if dev else 'protected'
    rows=obj('checks/'+folder+'-ledger.json')
    schedules=obj(folder+'/schedule.json')
    main={} if dev else obj('results/games.json')
    out={}
    for other in (['H'] if dev else ['H','Additive']):
        ct='N64' if dev else other
        runs=[q for q in rows if q['contrast']==ct]
        members={}
        for f in sorted(set(q['fit'] for q in runs)):
            who=next(q for q in schedules if q['contrast']==ct and q['fit']==f)
            members[f]=member([q for q in runs if q['fit']==f],who['players'][0])
            if not dev:assert abs(main[ct]['means'][f]-members[f]['score'])<1.e-9
        first=sorted(runs,key=lambda q:(q['fit'],q['index'],not q['white']))
        samples=[]
        for value in [1,0,.5]:
            row=next((q for q in first if q['point']==value),None)
            if row:samples.append(game(row,R/folder))
        info={} if dev else key(main[ct],'ordinary','protected','dropFit','flags','effect','cause','clock','withoutFlagPairs')
        out[other]=dict(members=members,examples=samples,stats=info)
    return out
def figures(dev):
    p=R/('verification/results' if dev else 'results')
    def load(k):return obj(p/(k+'.json'))
    cpu=load('cpu');advice=load('advice');static=load('static');decisions=load('decisions');tape=load('tape')
    def exposure(z):
        return dict(n=z['n'],roots=z['roots'],arms={k:key(y,'mse','mae','floatMSE','qmae') for k,y in z['arms'].items()})
    figures={}
    for a in (['choice'] if dev else ORD):
        x=static[a];y=x['leaf']['common']
        fixed={'root':exposure(x['roots']['any']),'leaf':exposure(y['any'])}
        fixed.update({k:exposure(t) for k,t in {**y['producers'],**y['strata']}.items()})
        tip={k:{name:dict(hints=t['hints'],savings={v:key(t['compare'][v],'mean','interval') for v in ('n','ns','paid')})
                for name,t in o.items() if name in ADVICE} for k,o in advice[a].items() if k!='pooledD4'}
        chip={}
        for mode in ['native','x64']:
            c=cpu[mode][a];prices=c['prices']
            chip[mode]=dict(bytes=c['starts']['bytes'],events=prices['events'],
                    kernels=prices['kernels'],thin={i:key(r,'0','2','3','4') for i,r in prices['thin'].items()},
                    whole={j:{k:y['mean'] for k,y in t['ms'].items()} for j,t in c['whole']['whole'].items() if j in ['4','5','N']})
        demand={k:key(t['low'],'roles','n','fits') for k,t in decisions[a]['comparisons'].items()}
        figures[a]=dict(fixed=fixed,advice=tip,hardware=chip,tape=tape[a]['meanUs'],demand=demand)
    return figures
def ending(dev):
    if dev:return []
    q=obj('verification/ending/pairs.json')['rows'];b=obj('measurement/ending.json')
    rows=[]
    for i,t in enumerate(q):
        cases=[]
        for j,x in enumerate(t['roots']):
            cases.append(dict(fen=x['fen'],best=x['answer'],choices=x['all'],
                gap={k:p[j] for k,p in b['gaps']['f00'][i].items()},
                searched={k:[line[-1][0] for line in h[1][2:5]] for k,h in b['history'][i][j].items()}))
        rows.append(dict(pair=t['moves'],contexts=cases))
    return rows
def payload(dev):
    fit='pilot0' if dev else 'f00'
    samples=['choice'] if dev else [*ORD,'panel','exposed']
    root=obj('verification/path-'+fit+'.json')
    rng=obj('contract.json')
    return dict(dev=dev,fit=fit,groups=figures(dev),cases=[q for a in samples for q in cases(a,fit)],
        games=games(dev),journey=root,ending=ending(dev),selection=obj('qualification/winners.json')['scores'],
        effort=rng['effort'],clock=rng['clock'],design=sha(R/'lock-design.json'),
        evidence=None if dev else sha(R/'lock-evidence.json'),model=key(obj(file(fit,'Neural').parent/'done.json'),'seed','rate','steps','examples','bytes','id','sha','records'))
def make(dev):
    pin(0);guard(dev)
    data=payload(dev)
    print('Explorer',len(data['cases']),'positions',len(data['games']),'contrasts',flush=True)
    template=(R/'instrument.html').read_text(encoding='utf8')
    for src in ['field.css','desk.js']:
        assert template.count('@@'+src+'@@')==1
        template=template.replace('@@'+src+'@@',(R/src).read_text(encoding='utf8'))
    assert template.count('@@data@@')==1
    text=template.replace('@@data@@',enc(stripped(data)).decode('ascii').replace('<',r'\u003c'))
    content=text.encode('utf8')
    if dev:(O/'Explorer-test.html').write_bytes(content)
    else:put('Explorer.html',content)
    print(len(content),'bytes',hashlib.sha256(content).hexdigest())
if __name__=='__main__':make('trial' in sys.argv)
