"""No tablebase is loaded by the engines. Perfect play labels are joined outside search."""
from contexts import *
from free20 import OBS
from evidence20 import guard,publish
import tiny20 as tb
from panel20 import authorized
def problem(dev):
    if not dev:return obj(tb.folder/'pairs.json')['rows']
    # Pre-excluded positions, for plumbing only. Two legal choices in different already seen placements.
    data=tb.proof()
    pairs=[];by=defaultdict(list)
    for i in obj(tb.folder/'exclusions.json')['layouts']:
        if data[i]==255:continue
        b=tb.fen(i,0)
        if not b.is_valid() or b.is_check():continue
        q=tb.certify(b,data)
        who=b.king(True)
        ok=[m for m in q if chess.parse_square(m[:2])==who]
        if len(ok)<2:continue
        a=(i>>12,who)
        for r in by[a]:
            both=sorted(set(ok)&set(r['all']))
            if len(both)<2:continue
            pairs.append(dict(group=(0,*a),moves=both[:2],roots=[r,dict(fen=b.fen(),all=q,answer=both[1])]))
            pairs[-1]['roots'][0]=dict(r,answer=both[0])
            break
        by[a].append(dict(fen=b.fen(),all=q))
        if len(pairs)==4:break
    assert len(pairs)==4
    return pairs
def scoring(test,view):
    z=[]
    for case in test:
        states=[]
        for r in case['roots']:
            b=chess.Board(r['fen'])
            states.append([])
            for mv in case['moves']:
                b.push_uci(mv)
                states[-1].append({k:-y for k,y in view.all(b).items()})
                b.pop()
        result={k:[pair[0][k]-pair[1][k] for pair in states] for k in OBS}
        assert result['MatchedLinear'][0]*result['MatchedLinear'][1]>=0
        z.append(result)
    return z
def produce(dev):
    pin(0)
    if not dev:authorized()
    t=clock()
    q=problem(dev);data=tb.proof()
    fits=['pilot0'] if dev else runs()
    u={}
    for a in fits:u[a]=scoring(q,View(a))
    demo=fits[0];games=[]
    with ExitStack() as s:
        players={k:opener(s,demo,k,stats_on=True) for k in OBS}
        for case in q:
            row=[]
            for r in case['roots']:
                b=chess.Board(r['fen'])
                assert tb.certify(b,data)==r['all']
                record={}
                for k,engine in players.items():
                    z=engine.query('fen '+r['fen'],'depth 5')
                    validate(b,z)
                    assert z['depth']==5 and z['total']==z['completed']
                    record[k]=sig(z)
                row.append(record)
            games.append(row)
    x=dict(fits=fits,gaps=u,history=games)
    put('verification/ending/practice.json' if dev else 'measurement/ending.json',x)
    print('PASS',len(q),'synthetic families',len(fits),'fits',round(clock()-t,2),flush=True)
def invariant(cases,record,fit,dev):
    from corners20 import explain,delta
    view=View(fit);links=[]
    for i,case in enumerate(cases):
        facts=[];z=[];scores=[];features=[]
        for r in case['roots']:
            b=chess.Board(r['fen'])
            for mv in case['moves']:
                b.push_uci(mv)
                v,s=view.cache['Neural'].run(b)
                z.append(s);scores.append(v)
                h,g=both(b,b.turn)
                facts.append([y-x for x,y in zip(h,g,strict=True)])
                features.append(Counter(list(rows(b,1))[int(not b.turn)]))
                child=b.turn
                b.pop()
        assert features[0]+features[3]==features[1]+features[2]
        plan=explain(view.cache['Neural'],z,child)
        assert abs(plan['raw']['round']/65536-delta(scores))<=2
        gap=record['gaps'][fit][i]['Neural']
        assert gap[0]-gap[1]==-delta(scores)
        diffs=[[x-y for x,y in zip(facts[j],facts[j+1],strict=True)] for j in [0,2]]
        assert diffs[0][0]==diffs[1][0]==0
        if diffs[0]==diffs[1]:
            for k in ['H','Additive']:
                for f in record['fits']:
                    a,b0=record['gaps'][f][i][k]
                    assert a*b0>=0
        links.append(dict(i=i,same=diffs[0]==diffs[1],facts=diffs,neural=plan))
    publish('ending-explanations.json',links,dev)
    return links
def evaluate(dev):
    pin(0);guard(dev)
    q=problem(dev)
    x=obj('verification/ending/practice.json' if dev else 'measurement/ending.json')
    links=invariant(q,x,x['fits'][0],dev)
    counts={}
    for side in [0,1]:
        idx=[i for i,v in enumerate(q) if v['group'][0]==side]
        results=counts[str(side)]={'pairs':len(idx),'sameInformation':sum(links[i]['same'] for i in idx)}
        for k in OBS:
            t=results[k]={}
            for a,y in x['gaps'].items():
                intervals=[[y[i][k][0],-y[i][k][1]] for i in idx]
                t[a]=dict(correct=sum(v>0 for u in intervals for v in u),both=sum(min(u)>0 for u in intervals),ties=sum(v==0 for u in intervals for v in u))
            for d in [3,4,5]:
                series=[[x['history'][i][r][k][1][d-1][-1][0] for r in [0,1]] for i in idx]
                z=[[m==q[i]['moves'][r] for r,m in enumerate(pair)] for pair,i in zip(series,idx)]
                t[str(d)]=dict(correct=sum(sum(row) for row in z),both=sum(all(row) for row in z),third=sum(m not in q[i]['moves'] for pair,i in zip(series,idx) for m in pair))
    if dev:
        old=obj('verification/results/endings.json')
        assert {k:{a:b for a,b in t.items() if a!='sameInformation'} for k,t in counts.items()}==old
    else:publish('endings.json',counts,dev)
    print('PASS hinge cases',len(q),'development',dev)
def practice():produce(True);evaluate(True)
def run():produce(False)
def report():evaluate(False)
if __name__=='__main__':globals()[sys.argv[1]]()
