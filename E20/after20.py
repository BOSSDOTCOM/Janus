"""Post-lock challenge of the metric and depth interpretations. No engine calls."""
from evidence20 import *
import re,io,itertools
import chess.pgn
import staticreport as sr
roles=['H','Additive','Neural','MatchedLinear']
def gain(values):
    return uncertainty((a,b,c) for a,b,c in values)
def starts():
    listed=obj('books/games.json')['records_selected']
    ref={(t['tag'],t['slot']):t for t in obj('checks/protected-ledger.json')}
    waves={w['tag']:w for w in obj('protected/schedule.json')}
    seen=defaultdict(dict)
    raw=defaultdict(Counter)
    depths=defaultdict(Counter)
    roledepths=defaultdict(Counter)
    events=0
    # The legal reader has already decoded every SAN. Independently recover first moves.
    pat=re.compile(r'\{([+\-M0-9.]*)/(\d+) ([0-9.]+)s, tl=(-?[0-9.]+)s, latency=-?[0-9.]+s, n=(\d+)')
    for f in sorted((R/'protected/games').glob('*/*/games.pgn')):
        tag=f.parent.parent.name
        wave=waves[tag.split('-')[0]]
        opp=wave['contrast']
        for slot,game in enumerate(f.read_text(encoding='utf8').split('[Event "')[1:],int(f.parent.name[1:])*2):
            h=ref[tag,slot];idx=h['index'];row=listed[idx]
            white='[White "Janus"]' in game
            assert white==h['white'] and wave['fit']==h['fit'] and h['contrast']==opp
            given=game.count('{book}')
            assert given==len(row['moves']) and h['fit']=='f%02d'%(idx//200)
            side=['Neural',opp] if white==(given%2==0) else [opp,'Neural']
            total=0
            for j,m in enumerate(pat.finditer(game)):
                cp,d,t,left,n=m.groups()
                d=int(d);n=int(n);ms=round(1000*float(t));k=side[j%2]
                if j==0:
                    assert d>=1 and round(1000*float(left))+ms==512
                    mv=game[:m.start()].split('}')[-1].split()[-1]
                    move=chess.Board(row['fen']).parse_san(mv).uci()
                    assert k not in seen[opp,idx]
                    seen[opp,idx][k]=dict(move=move,depth=d,ms=ms,nodes=n,tag=tag,slot=slot,cp=cp,idx=idx)
                raw[opp,k].update(n=1,depth=d,time=ms,node=n)
                depths[opp,k][d]+=1
                roledepths[opp,k,'winMate' if cp.startswith('+M') else 'lossMate' if cp.startswith('-M') else 'other'][d]+=1
                total+=1
            assert given+total==h['plies']
            events+=total
    assert events==2100497 and len(seen)==9600
    q=obj('results/games.json')
    data={}
    def price(matches,contrast):
        assert len(matches)==4800
        def interval(fn):
            return uncertainty((i//200,0,fn(a,b)) for i,(a,b) in enumerate(matches))
        def means(j):
            return {v:mean(z[j][v] for z in matches) for v in ['ms','depth','nodes']}
        def groups(x,y):
            return dict(n=len(x),same=sum(a['move']==b['move'] for a,b in x),stratum=y)
        tails=sorted((a['depth']-b['depth'],a['ms']-b['ms'],a['idx'],a,b) for a,b in matches)
        return dict(other=contrast,first=means(0),second=means(1),difference={key:interval(lambda a,b:a[key]-b[key]) for key in ['depth','nodes','ms']},
            depthGap=Counter(str(a['depth']-b['depth']) for a,b in matches),
            sameMove=interval(lambda a,b:a['move']==b['move']),
            matchingDepth=[groups([(a,b) for a,b in matches if (a['depth']==b['depth'])==v],v) for v in (False,True)],
            extremes=[tails[0],tails[-1]])
    for opp in ['H','Additive']:
        detail={}
        for j,k in enumerate(['Neural',opp]):
            r=raw[opp,k]
            assert all(v==q[opp]['clock'][j]['raw'][f] for f,v in r.items())
            def rates(hist):
                n=sum(hist.values());d=sum(x*y for x,y in hist.items())
                return dict(n=n,mass=n/r['n'],mean=d/n,contribution=d/r['n'])
            s=depths[opp,k]
            detail[k]=dict(hist=s,all=rates(s),cap8=mean(min(j,8) for j in s.elements()),
                           above8=sum(v*(w-8) for w,v in s.items() if w>8)/r['n'],
                           **{t:rates(roledepths[opp,k,t]) for t in ['winMate','lossMate','other']})
            assert abs(detail[k]['cap8']+detail[k]['above8']-r['depth']/r['n'])<1e-10
        data[opp]=dict(all=detail,opening=price([(seen[opp,i]['Neural'],seen[opp,i][opp]) for i in range(4800)],opp))
    data['repeat']=price([(seen['H',i]['Neural'],seen['Additive',i]['Neural']) for i in range(4800)],'same network, two matches')
    assert data['repeat']['matchingDepth'][1]['same']==data['repeat']['matchingDepth'][1]['n']
    return data
def ordinal(rows,effort):
    sample=defaultdict(list)
    for e in rows:sample[e['a'],e['i'],e['slot']].append(e)
    assert all(len(z)==3 and len(set(q['producer'] for q in z))==3 for z in sample.values())
    counts=Counter()
    quality=defaultdict(list)
    archive=[]
    for (a,i,slot),g in sample.items():
        for q,r in itertools.combinations(g,2):
            counts['all']+=1
            if q['fen'].split()[0]==r['fen'].split()[0] or q['black']!=r['black']:
                counts['samePlacement' if q['black']==r['black'] else 'oppositeTurn']+=1
                continue
            gap=q['labels'][effort]['cp']-r['labels'][effort]['cp']
            if not gap:counts['teacherTie']+=1;continue
            counts['nonzero']+=1
            if abs(gap)>=100:counts['wide']+=1
            picked={}
            for f,y in q['scores'].items():
                s={k:(y[k][0]-r['scores'][f][k][0])*gap for k in roles}
                correct={k:(1 if x>0 else 0 if x<0 else .5) for k,x in s.items()}
                for k,c in correct.items():quality['all',k].append(((a,i),f,c))
                for k in roles:
                    if k!='Neural':
                        for tag in ['all',str(slot)]+(['wide'] if abs(gap)>=100 else []):
                            quality[tag,'vs'+k].append(((a,i),f,correct['Neural']-correct[k]))
                if f=='f00':picked=correct
            if picked['Neural']!=picked['Additive']:
                archive.append([gap,a,i,slot,q['producer'],r['producer'],picked])
    outcomes={tag:{k:gain(v) for (t,k),v in quality.items() if t==tag} for tag in sorted(set(t for t,k in quality))}
    return dict(counts=counts,results=outcomes,f00Mismatch=archive)
def scales(z,effort=0):
    def profile(v):
        if not v:return {'n':0}
        a=defaultdict(list)
        for q in v:
            p=q['labels'][effort]['cp']
            for f,k in q['scores'].items():
                for name in roles:
                    y=k[name][0]
                    a[name].append((abs(p-y),(sr.prob(y)-sr.prob(p))**2,abs(y),min(abs(p-y),300),p*y<0))
        return dict(n=len(v),teacher=mean(abs(q['labels'][effort]['cp']) for q in v),models={
            k:dict(zip(['mae','mse','amplitude','cap300','opposite'],[mean(d) for d in zip(*t)]))for k,t in a.items()})
    v=[q for q in z if q['labels'][effort]['mate'] is None]
    x=groups(v,lambda q:next(str(t) for t in [100,300,1500,1000000] if abs(q['labels'][effort]['cp'])<=t))
    return dict(rows=len(z),nonmate=profile(v),bins={k:profile(d) for k,d in sorted(x.items())},
        bySlot={k:profile(d) for k,d in groups(v,lambda q:q['slot']).items()},
        filter={k:profile(d) for k,d in groups(v,lambda q:str(q['labels'][effort]['quiet'])).items()})
def risks():
    y=sr.st.unpack_union()
    z=[q for q in y if q['a'] in ('test','rep') and q['producer'] in sr.P]
    r=[q for q in y if q['a'] in ('test','rep') and q['producer']=='root']
    base=sr.common(sr.available(z,0))
    strong=sr.common(sr.available(z,1))
    shared=sr.common(sr.available(base,1))
    results={}
    for name,v,e in [('base',base,0),('strong',strong,1),('sharedLow',shared,0),('sharedHigh',shared,1)]:
        results[name]=dict(values=scales(v,e),ordinal=ordinal(v,e))
    for a in ['test','rep']:
        results[a]=dict(ordinal=ordinal([q for q in base if q['a']==a],0))
    results['roots']=scales(sr.available(r))
    for k,m in results['base']['values']['nonmate']['models'].items():
        assert abs(m['mae']-obj('results/static.json')['both']['leaf']['common']['any']['arms'][k]['mae'])<1e-12
    return results
if __name__=='__main__':
    pin(0)
    guard(False)
    print(utc(),'pool decisions',flush=True)
    prices=starts()
    print(utc(),'check ordinal sensitivity',flush=True)
    metrics=risks()
    publish('after.json',dict(depth=prices,scale=metrics))
    print(utc(),'PASS',len(prices),'opening comparisons',list(metrics),flush=True)
