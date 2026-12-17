"""No score.py or report data used to form these estimates."""
from lab18 import *
from audit import catch
from arena18 import pairs
def reconcile(a,b,inc):
 assert abs(a+inc-b[0]-b[1])<=2
def check_colors(a,b):assert a!=b
def interval(n,x):
 assert n==len(x) and n in (16,4)
 mean=sum(x)/n;se=math.sqrt((sum(t*t for t in x)-n*mean*mean)/(n*(n-1)))
 return mean,mean-se*(2.13144954556 if n==16 else 3.182446305)
def playcheck():
 catch('pseudoreplication',interval,6400,[.5]*16)
 catch('same colors',check_colors,'Janus','Janus')
 catch('clock unit',reconcile,506,[.01,502],6)
 links=rd('map.json');saved=rd('results/strength.json');by=defaultdict(lambda:defaultdict(dict))
 logs=defaultdict(Counter);signs=defaultdict(Counter);mismatch=Counter()
 for w,q in rd('entrants.json').items():
    a=q['fit'];k=q['contrast'];inc=3 if k=='bridge' else 6
    assert q['models']==[links[a].get(u,u) for u in pairs[k]]
    for j in range(5):
        dir=root18/'games'/(w+'-'+str(j))
        order=json.loads((dir/'run.json').read_bytes())['order']
        for f in sorted(dir.glob('b*/games.pgn')):
            games=f.read_text().split('[Event ')[1:];assert len(games)==20
            for t,g in enumerate(games):
                h=dict(re.findall(r'^\[(\w+) "(.*?)"\]',g,re.M))
                assert h['TimeControl']==('0.25+0.003' if inc==3 else '0.5+0.006')
                val={'1-0':2,'0-1':0,'1/2-1/2':1}[h['Result']]
                if h['White']=='Control':val=2-val
                signs[k][val]+=1
                if t%2:
                    check_colors(col,h['White']);logs[k][val+v]+=1
                    idx=order[int(f.parent.name[1:])+t//2]
                    assert idx not in by[k][a]
                    by[k][a][idx]=(val+v)*.25
                else:v=val;col=h['White']
                left=[(250 if inc==3 else 500)+inc]*2
                for ply,txt in enumerate(re.findall(r'\{(.*?)\}',g)):
                    if txt=='book':continue
                    z=re.search(r'([\d.]+)s, tl=(-?[\d.]+)s',txt);assert z
                    elapsed,remain=[round(1000*float(x)) for x in z.groups()]
                    if abs(left[ply%2]+inc-elapsed-remain)>2:mismatch[w]+=1
                    left[ply%2]=remain
 for k,r in saved.items():
    if k not in by:continue
    Q=by[k];x=[sum(b.values())/len(b) for _,b in sorted(Q.items())]
    assert logs[k]==Counter({j:n for j,n in enumerate(r['hist'])}) and [signs[k][j] for j in [2,1,0]]==r['wdl']
    assert x==r['scores'] and all(abs(u-v)<1e-10 for u,v in zip(interval(len(x),x),r['ci']))
    assert all({str(i):y for i,y in b.items()}==r['points'][g] for g,b in Q.items())
    print(k,len(Q),interval(len(x),x),flush=True)
 for w,z in rd('results/clocks.json').items():assert mismatch[w]==len(z['out'])
 print('PGN header, pair and clock reconstruction passed',sum(mismatch.values()))
def diagnosis():
 for a in ['test','repeat']:
    bk=book18(a);idx=rd('map.json')
    totals=defaultdict(list)
    for i,z in enumerate(bk):
        rec=rd(f'probe/{a}/{i:03}.json');assert rec['game']==z['game'];b=board(z['moves'])
        chosen={v['20']['move'] for v in rec['q'].values()}
        for v in rec['q'].values():validate(b,v['20'])
        assert len(rec['labels'])==1+(i%6==0)
        for n,k in rec['labels'].items():
            assert chosen<=set(k['forced']) and k['free']['pv'][0] in k['forced']
            for m,v in k['forced'].items():
                assert v['pv'][0]==m
                leaf=b.copy()
                for u in v['pv']:leaf.push_uci(u)
            best=max(v['cp'] for v in k['forced'].values())
            for g,tab in idx.items():
                for label in ['Shallow60','Stable60','H']:
                    move=rec['q'][tab.get(label,label)]['20']['move']
                    totals[n,label].append(best-max(best-300,k['forced'][move]['cp']))
    for (n,label),x in totals.items():
        assert abs(sum(x)/len(x)-rd('results/'+a+n+'.json')['all']['level'][label]['ci'][0])<1e-8
    print('diagnostic',a,len(bk))
if __name__=='__main__':playcheck();diagnosis()
