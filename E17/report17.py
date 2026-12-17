from examine17 import *
from contrasts import estimate,regret,pos,value
import re
def interval(y,z=2.498):
 m=st.mean(y);width=z*st.stdev(y)/len(y)**.5
 return [m,m-width,m+width]
def fam(y,f,z=2.498):
 t=defaultdict(list)
 for v,g in zip(y,f):t[g].append(v)
 n=len(y);m=st.mean(y);k=len(t)
 se=(k/(k-1)*sum((sum(l)-m*len(l))**2 for l in t.values()))**.5/n
 omitted=[(sum(y)-sum(l))/(n-len(l)) for l in t.values()]
 return dict(n=k,interval=[m-z*se,m+z*se],omit=[min(omitted),max(omitted)])
def game_analysis():
 import score,clockcheck
 score.here=clockcheck.here=root17
 score.read=clockcheck.read=read17;score.put=put;score.side=arena.side17
 target=[];times={};output={}
 for k,blocks in (dict(trial=['dev'])|read17('entrants.json')['blocks']).items():
    ledger=[];pairs={};f=[];zs=[]
    for block in blocks:
        z=score.raw(block,target)
        if k=='trial':continue
        times[block]=clockcheck.clock(block)
        zs.append(z)
        assert not set(z['scores'])&pairs.keys()
        pairs.update(z['scores'])
        for path in sorted((root17/'games').glob(block+'-*')):
            meta=json.load(open(path/'run.json'));cfg=meta['config']
            assert cfg['models']==read17('entrants.json')['players'][block]
            for i in range(0,len(meta['order']),10):
                manager=(path/f'b{i:03}/manager.log').read_text()
                games=re.findall(r'^Finished game (\d+) \((\w+) vs (\w+)\): (\S+) \{(.*?)\}',manager,re.M)
                assert len(games)%2==0
                for idx,(n,w,b,r,why) in enumerate(games):
                    pts=0.5 if r.startswith('1/2') else int(r[0] if w=='Janus' else r[-1])
                    ledger.append(dict(index=meta['order'][i+idx//2],win=pts,color=w=='Janus',block=block,lane=cfg['cpus'],first=games[0][1]=='Janus',reason=why))
    if k=='trial':continue
    book=book17('slow' if k=='slow' else 'match')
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
    z=1.96 if k=='slow' else 2.498
    by=[y[i*len(y)//3:(i+1)*len(y)//3] for i in range(3)]
    means=list(map(st.mean,by));m=st.mean(means)
    err=z*sum(st.variance(b)/len(b) for b in by)**.5/3
    ci=[m,m-err,m+err]
    factor=fam(y,f,z)
    residuals=Counter()
    for i,q in enumerate(y):residuals[f[i]]+=q-means[3*i//len(y)]
    G=len(residuals);se=(G/(G-1)*sum(r*r for r in residuals.values()))**.5/len(y)
    factor.update(interval=[m-z*se,m+z*se],fitOmit=[min(st.mean(x for x,t in zip(y,f) if t!=g) for g in set(f)),max(st.mean(x for x,t in zip(y,f) if t!=g) for g in set(f))])
    elo=[400*math.log10(v/(1-v)) for v in ci]
    def strat(key):
        return {str(j):st.mean(t['win'] for t in ledger if t[key]==j) for j in sorted(set(r[key] for r in ledger))}
    clocks=[]
    for j in (0,1):
        raw=[r['clock'][j] for r in zs]
        n=sum(r['n'] for r in raw)
        clocks.append(dict(tags=n,sec=sum(r['elapsed'] for r in raw),visits=sum(r['nodes'] for r in raw),depth=sum(r['depth']*r['n'] for r in raw)/n))
    o=dict(hist=hist,wdl=[sum(t['win']==x for t in ledger) for x in (1,.5,0)],score=ci,elo=elo,cluster=factor,fits=[interval(b,1.96) for b in by],clock=clocks,ends=Counter(t['reason'] for t in ledger),flags=flags,clean=interval(clean,z),strata={j:strat(j) for j in ['color','lane','block','first']},warnings=sum(sum(r['messages'].values()) for r in zs))
    print(k,o,flush=True);output[k]=o;put('results/ledger-'+k+'.json',ledger)
 judge=base/'out/e17judge.exe'
 sp.run(['clang++','-std=c++20','-O2','-DCORE_PORTABLE','E12/audit/games.cpp','-o',judge],check=True)
 sp.run([judge],input='\n'.join(target)+'\n',text=True,check=True)
 put('results/games.json',output);put('results/clocks.json',times)

def diagnostic(a):
 rows=obs17(a);book=book17(a)
 idx=read17('map.json')
 def link(g,m):return idx[g][m] if m!='H' else 'H'
 def L(r,m,g,n=60000):return regret(r,link(g,m),'20',n)
 def move(r,m,g):return pos(r,link(g,m),'20')
 stats0={};contrasts={}
 for m in [*idx['a'],'H']:
    vals=[[L(r,m,g) for g in 'abc'] for r in rows]
    y=list(itertools.chain.from_iterable(vals))
    q=[r['q'][link(g,m)]['20'] for r in rows for g in 'abc']
    stats0[m]=dict(loss=st.mean(y),ci=interval(list(map(st.mean,vals)),1.96),fits=[interval(list(v),1.96) for v in zip(*vals)],
        tail=st.mean(sorted(y)[-len(y)//10:]),severe=sum(i>=100 for i in y),count=len(y),
        depth=st.mean(last(t)['d'] if t['iters'] else 0 for t in q),wall=st.mean(t['wall'] for t in q),
        visits=st.mean(last(t)['n'] if t['iters'] else 0 for t in q))
 pairs=read17('entrants.json')['matches']|dict(efficiency=['WorkStable','WorkAxiom'],picked=['MatchAxiom','MatchRandom'],
   price=['MatchAxiom','MatchConflict'],pick2=['MatchAxiom','MatchMargin'],extra=['RichAxiom','RichShallow'],
   ax=['Axiom','Shallow'],dual=['Stable','Deep'],random=['Random','Shallow'])
 for k in ['Shallow','Axiom']:
    for t in ['Rich','Reg']:pairs[t+k]=[t+k,k]
 for label,(u,w) in pairs.items():
    V=[];c=Counter();stage=defaultdict(list);detail=[]
    for i,r in enumerate(rows):
        y=[];hard=max(t['cp'] for t in r['labels']['60000']['forced'].values())-min(t['cp'] for t in r['labels']['60000']['forced'].values())
        for g in 'abc':
            old,new=L(r,w,g),L(r,u,g);d=old-new;y.append(d)
            c['improve']+=d>=25;c['harm']+=d<=-25;c['damage']+=old<=15 and new>=100;c['save']+=new<=15 and old>=100
            c['same']+=move(r,u,g)==move(r,w,g)
            if '180000' in r['labels']:
                c['checked']+=1
                delta=lambda n:value(r,move(r,u,g),n)-value(r,move(r,w,g),n)
                c['reverse']+=delta(60000)*delta(180000)<0
                detail.append(L(r,w,g,180000)-L(r,u,g,180000))
        V.append(y)
        stage['early' if len(book[i]['moves'])<30 else 'late'].append(st.mean(y))
        stage['hard' if hard>=100 else 'ordinary'].append(st.mean(y))
    b=[st.mean(v) for v in V]
    contrasts[label]=dict(order=[u,w],ci=interval(b),fits=[interval(list(v),1.96) for v in zip(*V)],cluster=fam(b,[x['family'] for x in book]),trim=[st.mean(sorted(b,key=abs)[:-n]) for n in [1,5]],signed=b,counts=c,phase={k:[len(v),st.mean(v)] for k,v in stage.items()},late=st.mean(detail),upper=interval(b,1.645)[2])
 out=dict(summary=stats0,contrasts=contrasts,ordinary=sum(r['ordinary'] for r in rows),teacher=sum(r['teacher'] for r in rows),mates=sum(z['mate'] is not None for r in rows for j in r['labels'].values() for z in j['forced'].values()))
 print(a,[(k,t['ci']) for k,t in contrasts.items()][:5])
 put('results/'+a+'.json',out)
if __name__=='__main__':
 for a in sys.argv[1:]:
    if a=='games':game_analysis()
    else:diagnostic(a)
