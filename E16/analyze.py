from examine import *
from contrasts import estimate,regret,pos,value
import re
def interval(y,z=2.394):
 m=st.mean(y);width=z*st.stdev(y)/len(y)**.5
 return [m,m-width,m+width]
def fam(y,f,z=2.394):
 t=defaultdict(list)
 for v,g in zip(y,f):t[g].append(v)
 n=len(y);m=st.mean(y);k=len(t)
 se=(k/(k-1)*sum((sum(l)-m*len(l))**2 for l in t.values()))**.5/n
 omitted=[(sum(y)-sum(l))/(n-len(l)) for l in t.values()]
 return dict(n=k,interval=[m-z*se,m+z*se],omit=[min(omitted),max(omitted)])
def game_analysis():
 import score,clockcheck
 score.here=clockcheck.here=loc
 score.read=clockcheck.read=load;score.put=save;score.side=arena.side16
 target=[];times={};output={}
 for k,blocks in (dict(trial=['solo','pilot'])|load('entrants.json')['blocks']).items():
    ledger=[];pairs={};f=[];zs=[]
    for block in blocks:
        z=score.raw(block,target)
        if k=='trial':continue
        times[block]=clockcheck.clock(block)
        zs.append(z)
        assert not set(z['scores'])&pairs.keys()
        pairs.update(z['scores'])
        for path in sorted((loc/'games').glob(block+'-*')):
            meta=json.load(open(path/'run.json'));cfg=meta['config']
            assert cfg['models']==load('entrants.json')['matches']['parent' if k=='slow' else k]
            for i in range(0,len(meta['order']),10):
                manager=(path/f'b{i:03}/manager.log').read_text()
                games=re.findall(r'^Finished game (\d+) \((\w+) vs (\w+)\): (\S+) \{(.*?)\}',manager,re.M)
                assert len(games)%2==0
                for idx,(n,w,b,r,why) in enumerate(games):
                    pts=0.5 if r.startswith('1/2') else int(r[0] if w=='Janus' else r[-1])
                    ledger.append(dict(index=meta['order'][i+idx//2],win=pts,color=w=='Janus',block=block,lane=cfg['cpus'],first=games[0][1]=='Janus',reason=why))
    if k=='trial':continue
    book=book16('slow' if k=='slow' else 'match')
    assert sorted(pairs)==list(range(len(book)))
    y=[];clean=[];flags=Counter()
    for a,b in zip(ledger[::2],ledger[1::2]):
        p=(a['win']+b['win'])/2;assert a['index']==b['index'] and pairs[a['index']]==p
        y.append(p);f.append(book[a['index']]['family'])
        count=0
        for t in a,b:
            if 'time' in t['reason'].lower():flags[str(t['win'])]+=1;count+=1
        if not count:clean.append(p)
    hist=[y.count(i/4) for i in range(5)]
    z=1.96 if k=='slow' else 2.394
    ci=interval(y,z);elo=[400*math.log10(v/(1-v)) for v in ci]
    def strat(key):
        return {str(j):st.mean(t['win'] for t in ledger if t[key]==j) for j in sorted(set(r[key] for r in ledger))}
    clocks=[]
    for j in (0,1):
        raw=[r['clock'][j] for r in zs]
        n=sum(r['n'] for r in raw)
        clocks.append(dict(tags=n,sec=sum(r['elapsed'] for r in raw),visits=sum(r['nodes'] for r in raw),depth=sum(r['depth']*r['n'] for r in raw)/n))
    o=dict(hist=hist,wdl=[sum(t['win']==x for t in ledger) for x in (1,.5,0)],score=ci,elo=elo,cluster=fam(y,f,z),clock=clocks,ends=Counter(t['reason'] for t in ledger),flags=flags,clean=interval(clean,z),strata={j:strat(j) for j in ['color','lane','block','first']},warnings=sum(sum(r['messages'].values()) for r in zs))
    print(k,o,flush=True);output[k]=o;save('results/ledger-'+k+'.json',ledger)
 judge=base/'out/e16judge.exe'
 sp.run(['clang++','-std=c++20','-O2','-DCORE_PORTABLE','E12/audit/games.cpp','-o',judge],check=True)
 sp.run([judge],input='\n'.join(target)+'\n',text=True,check=True)
 save('results/games.json',output);save('results/clocks.json',times)
def diagnostic(a):
 rows=observations(a);book=book16(a)
 idx=load('map.json');candidate=load('entrants.json')['candidate']
 ms=sorted(rows[0]['q']);summary={};contrasts={}
 for m in ms:
    modes=summary[m]={}
    for t in rows[0]['q'][m]:
        v=[regret(r,m,t) for r in rows]
        q=[r['q'][m][t] for r in rows]
        modes[t]=dict(loss=st.mean(v),tail=st.mean(sorted(v)[-16:]),severe=sum(x>=100 for x in v),
            depth=st.mean(last(y)['d'] if y['iters'] else 0 for y in q),wall=st.mean(y['wall'] for y in q),visits=st.mean(last(y)['n'] if y['iters'] else 0 for y in q))
 def link(g,m):return idx[g][m] if m!='H' else 'H'
 for k,(m,c) in dict(update=['Full','Frozen'],adapt=['Axiom',simple],parent=[candidate,'H'],more=['More','Frozen'],ablated=['Axiom','Ridge'],scrambled=['Axiom','Shuffle'],broad=['BB','BF'],quiet=['QB','QF'],changed=['BF','QF']).items():
    modes=contrasts[k]={}
    for t in summary[link('a',m)]:
        if any(t not in summary[link(g,z)] for g in 'abc' for z in [m,c]):continue
        v=[];cnt=Counter()
        for r in rows:
            y=[]
            for g in 'abc':
                u,w=link(g,m),link(g,c)
                old,new=regret(r,w,t),regret(r,u,t);d=old-new;y.append(d)
                cnt['improve']+=d>=25;cnt['harm']+=d<=-25
                cnt['damage']+=old<=15 and new>=100;cnt['save']+=new<=15 and old>=100
                cnt['same']+=pos(r,u,t)==pos(r,w,t)
                if '150000' in r['labels']:
                    cnt['checked']+=1
                    delta=lambda n:value(r,pos(r,u,t),n)-value(r,pos(r,w,t),n)
                    cnt['reverse']+=delta(60000)*delta(150000)<0
            v.append(y)
        b=[st.mean(u) for u in v]
        modes[t]=dict(ci=interval(b),fits=[st.mean(u) for u in zip(*v)],cluster=fam(b,[q['family'] for q in book]),trim=[st.mean(sorted(b,key=abs)[:-n]) for n in [1,5]],counts=cnt)
 path={}
 weights=load('models.json')
 for m in rows[0]['forced']:
    if m=='H':continue
    cases=[]
    for i,r in enumerate(rows):
        x,y=r['forced']['H'];b=board(book[i]['moves']);p,q=x['move'],y['move']
        first,new=pos(r,'H','3'),pos(r,m,'3')
        if first!=p or any(last(u)['kind']!='cp' or len(last(u)['pv'])<2 for u in [x,y,*r['forced'][m]]):continue
        old=[view(b,last(u)) for u in (x,y)]
        if any(dot(prior,l)!=last(u)['score'] for l,u in zip(old,[x,y])):continue
        pred=dot(weights[m],difference(old))
        if pred>=0:continue
        l,h=[last(u) for u in r['forced'][m]]
        changed=any(last(u)['pv'][1]!=j['pv'][1] for u,j in [(x,l),(y,h)])
        cases.append([i,pred,l['score']-h['score'],changed,'switch' if new==q else 'stay' if new==p else 'third',loss(r,p)-loss(r,new)])
    path[m]=cases
 out=dict(summary=summary,contrasts=contrasts,path=path,mates=sum(z['mate'] is not None for r in rows for j in r['labels'].values() for z in j['forced'].values()))
 print(a,[(k,q['20']['ci']) for k,q in contrasts.items()])
 save('results/'+a+'.json',out)
if __name__=='__main__':
 for a in sys.argv[1:]:
    if a=='games':game_analysis()
    elif a=='plan':plan()
    else:diagnostic(a)
