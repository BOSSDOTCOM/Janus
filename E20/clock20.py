"""Read the *recorded* signed Fastchess clock fields. Leave play and primary scores alone."""
from pathlib import Path
from decimal import Decimal
from collections import Counter
import re,sys,hashlib,json
import replay20 as pgn
import scorecheck as sc
R=Path(__file__).resolve().parent

class TagSyntax:
    # Only the latency group gains a sign. Preserve raw PGN incidences in the primary ledger.
    I=re.I
    M=re.M
    findall=staticmethod(re.findall)
    @staticmethod
    def search(expr,text,*args):
        if 'latency=' in expr:
            assert expr==r'([\d.]+)s, tl=(-?[\d.]+)s, latency=([\d.]+)s, n=(\d+)'
            expr=expr.replace(r'latency=([\d.]+)',r'latency=(-?[\d.]+)')
        return re.search(expr,text,*args)
pgn.re=TagSyntax

require=sc.require
def timing(t):
    # Parse signed decimal milliseconds without losing the sign in "-0.001".
    pat=r'(?<!\S)(\d+\.\d{3})s, tl=(-?\d+\.\d{3})s, latency=(-?\d+\.\d{3})s, n=(\d+)\b'
    m=re.search(pat,t)
    require(m,'clock syntax')
    used,left,lag=[int(Decimal(v)*1000) for v in m.groups()[:3]]
    depth=re.search(r'/(\d+) ',t)
    nodes=int(m[4])
    placeholder=t.startswith('/0 ') and nodes==lag==left==0
    require((left!=0) or placeholder,'unexplained zero clock')
    return used,left,lag,nodes,int(depth[1]) if depth else 0,int(depth is None),placeholder

def observe(comments,declared,reason):
    balances=[506,506]
    stats=[Counter(),Counter()]
    faults=[];flag=None
    for j,t in enumerate(comments):
        if t=='book':continue
        used,shown,lat,n,dp,nod,missing=timing(t)
        side=j%2
        remaining=balances[side]-used
        final=j==len(comments)-1 and declared
        if final:
            require(remaining<0,'flag without overrun')
            over=re.search(r'\((\d+)ms overrun\)',reason)
            require(over and int(over[1])==-remaining,'overrun')
            flag=(side,j,-remaining)
            after=remaining
        else:
            require(remaining>=0,'unrecorded overrun')
            after=remaining+6
        if missing and not final:
            # Recover only if the *next move of this side* independently verifies the previous balance.
            require(j+2<len(comments),'no closing tag')
            ahead=timing(comments[j+2])
            require(not ahead[-1] and ahead[1]==after-ahead[0]+6,'no corroborating balance')
        elif not missing:
            require(shown==after,'balance')
        if missing or final or lat<0:
            faults.append(dict(ply=j+1,prior=balances[side],used=used,shown=shown,computed=after,missing=missing,flag=final,latency=lat))
        stats[side].update(n=1,missing=nod,time=used,node=n,depth=dp,lat=lat)
        balances[side]=after
    require(bool(flag)==declared,'missing flag')
    return stats,flag,faults

def extract(body,authors,index,labels,reported):
    tags=dict(re.findall(r'^\[(\w+) "(.*)"\]$',body,re.M))
    require(tags['TimeControl']=='0.5+0.006','wrong clock')
    require((tags['White'],tags['Black'])==labels,'wrong color')
    for tag,side in zip(('White','Black'),labels):
        require(tags['Engine'+tag+'Name']=='Janus 0.1','other program')
        require(tags['Engine'+tag+'Author']==authors[side],'identity')
    result=tags['Result']
    require(result==reported[0] and body.strip().endswith(result),'result mismatch')
    forfeit=tags['Termination']=='time forfeit'
    require(forfeit==('loses on time' in reported[1]),'missing forfeit')
    require(tags['Termination'] in ('normal','time forfeit'),'other termination')
    comments=re.findall(r'\{([^}]*)\}',body)
    require(len(comments)==int(tags['PlyCount']),'tags')
    meta,flag,_=observe(comments,forfeit,reported[1])
    flags=[]
    if flag:
        side,j,over=flag
        require(result==('0-1' if not side else '1-0'),'time outcome')
        flags.append([labels[side],j,over])
    score={'1-0':2,'0-1':0,'1/2-1/2':1}[result]
    if labels[0]!='Janus':meta.reverse();score=2-score
    return dict(index=index,units=score,white=labels[0]=='Janus',plies=len(comments),metrics=meta,flags=flags)
sc.extract=extract

def census():
    # Status and clocks only, no aggregation by player or fit.
    samples=[];n=0;games=0;flags=0
    for path in sorted((R/'protected/games').glob('*/*/games.pgn')):
        text=path.read_text(encoding='utf8').split('[Event "')[1:]
        require(len(text)==20,'incomplete batch')
        for i,body in enumerate(text):
            c=re.findall(r'\{([^}]*)\}',body)
            meta,f,x=observe(c,'[Termination "time forfeit"]' in body,c[-1])
            n+=sum(v['n'] for v in meta);games+=1;flags+=int(bool(f))
            if x:samples.append(dict(path=path.relative_to(R).as_posix(),ordinal=i+1,data=x))
    require(games==19200,'schedule')
    row=dict(games=games,comments=n,forfeits=flags,samples=samples)
    sc.save('verification/clock-tags.json',row)
    print('PASS',games,'games',n,'tags',flags,'overruns, signed latency and corroborated placeholders',flush=True)

def tests():
    a='/0 0.492s, tl=0.000s, latency=0.000s, n=0'
    b='0.42/2 0.006s, tl=0.506s, latency=-0.001s, n=33'
    c='0.42/2 0.003s, tl=0.023s, latency=0.000s, n=55'
    d='0.42/2 0.507s, tl=-0.001s, latency=0.000s, n=55'
    assert observe([a,b,c],False,'')[0][1]['lat']==-1
    assert observe([d],True,'(1ms overrun)')[1]==(0,0,1)
    rejected=0
    for args in [([a,b,c.replace('0.023','0.022')],False,''),([d],False,''),
                 ([d],True,'(2ms overrun)'),([d.replace('-0.001','0.001')],True,'(1ms overrun)'),
                 ([a,b],False,''),([a.replace('n=0','n=1'),b,c],False,'')]:
        try:observe(*args)
        except ValueError:rejected+=1
    assert rejected==6
    sc.execute('qualification')
    print('PASS clock mutations',rejected,flush=True)

if __name__=='__main__':
    assert not sys.flags.optimize
    for arg in sys.argv[1:]:
        if arg=='replay':pgn.read('protected')
        elif arg=='score':sc.execute('protected')
        elif arg=='tests':tests()
        elif arg=='pilot':pgn.read('qualification')
        elif arg=='census':census()
        else:raise ValueError(arg)
