"""Pessimistic post hoc checks. Use only match headers, raw results and supplied books."""
from pathlib import Path
from collections import defaultdict,Counter
import math,sys,re,json,statistics as stat
here=Path(__file__).resolve().parent
from functools import cache
@cache
def read(path):return json.loads((here/path).read_bytes())
def bounds(x):
    # With independent fit scores and mu their average expectation,
    # E prod scores <= mu**n. Apply one tail at .05/(2*2), and similarly to 1-X.
    n=len(x)
    def lower(y):return (.0125*math.prod(y))**(1/n)
    return [lower(x),1-lower([1-q for q in x])]
def evaluation(who,events):
    results=read('results/games.json')[who]
    byfit=defaultdict(list);byindex=defaultdict(list);byfirst=defaultdict(list);totals=Counter()
    for role,fit,index,white,p,flag,opening in events:
        if role!=who:continue
        if flag:totals['flags']+=1
        totals['WDL'[2-p]]+=1
        byfit[fit].append(p)
        byindex[index].append((fit,white,p))
        byfirst[opening].append(p)
    assert set(byindex)==set(range(4800)) and len(byfit)==24
    for idx,t in byindex.items():
        assert len(t)==2 and t[0][0]==t[1][0]==idx//200 and t[0][1]!=t[1][1]
    assert [totals[t] for t in 'WDL']==results['wdl']
    assert all(len(t)==400 for t in byfit.values())
    u=[sum(byfit[i]) for i in range(24)]
    x=[t/800 for t in u]
    assert x==[results['means'][f'f{j:02}'] for j in range(24)]
    share=stat.mean(x)
    def lower(y):
        return stat.mean(y)-2.3978750647*stat.stdev(y)/math.sqrt(len(y))
    # Sensitivity only. If all results of the highest-scoring fit(s) were actually defeats.
    destroyed=[]
    y=sorted(x)
    for k in range(1,6):
        v=y[:-k]+[0]*k
        destroyed.append(dict(k=k,mean=stat.mean(v),lower=lower(v)))
    def grouping(size):
        vs=[stat.mean(x[i:i+size]) for i in range(0,len(x),size)]
        assert len(vs)*size==len(x)
        return dict(groups=len(vs),limits=bounds(vs))
    return dict(counts=totals,score=share,fitAmounts800=u,minimum=math.ceil((sum(u)-9600)/4),
                limits=bounds(x),styles=[grouping(k) for k in (1,2,3,4,6)],
                largest=destroyed,nFamilies=len(byfirst),equalFamily=stat.mean(stat.mean(v)/2 for v in byfirst.values()),
                duplicateOpenings=len(set(i for i in byindex if len(byindex[i])>2)))
def records():
    ids=set()
    for file in sorted((here/'protected/games').glob('*/*/games.pgn')):
        supplied=[int(t) for t in re.findall(r'\[Event "Opening (\d+)"\]',(file.parent/'book.pgn').read_text())]
        assert len(supplied)==10
        records=file.read_text(encoding='utf8').split('[Event "')[1:]
        assert len(records)==20
        for i,source in enumerate(records):
            tags=dict(re.findall(r'^\[(\w+) "(.*)"\]$',source,re.M))
            a=tags['EngineWhiteAuthor'];b=tags['EngineBlackAuthor']
            white=' NNUE ' in a
            if not white:a,b=b,a
            kind='H' if b=='Project Janus' else 'Additive'
            assert ' NNUE ' in a and (' ADD ' in b or kind=='H')
            index=supplied[i//2];fit=index//200
            for name,author in [('Neural',a),(kind,b)]:
                if name=='H':continue
                expected=read(f'fits/f{fit:02}/{name}/done.json')['id']
                assert author.endswith(' '+expected)
            point={'1-0':2,'0-1':0,'1/2-1/2':1}[tags['Result']]
            two=tuple(t[0] for t in re.findall(r'(\b[a-hNBRQKO][-O1-8x+#=a-hNBRQK]*) (\{book\})',source)[:2])
            assert len(two)==2
            key=(kind,index,white)
            assert key not in ids
            ids.add(key)
            yield kind,fit,index,white,(point if white else 2-point),tags['Termination']=='time forfeit',two
if __name__=='__main__':
    from util20 import pin,put
    pin(0)
    assert __debug__ and (here/'lock-evidence.json').is_file()
    games=list(records())
    assert len(games)==19200
    z={k:evaluation(k,games) for k in ['H','Additive']}
    for k,v in z.items():print(k,v['limits'],v['counts'],v['nFamilies'])
    put('results/challenge.json',z)
