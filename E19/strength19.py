from play19 import *
from infer19 import *
def aggregate(k,v):
 fits=sorted(set(g['fit'] for g in v));assert len(fits)==24
 p={a:{} for a in fits};clean=[];timeout=Counter();family=defaultdict(list)
 for u,w in zip(v[::2],v[1::2]):
    a=u['fit'];i=u['index'];assert i not in p[a] and i==w['index'] and u['white']!=w['white']
    y=p[a][i]=(u['point']+w['point'])/2
    family[u['family']].append(y)
    q=[g['point'] for g in [u,w] if 'time' in g['reason'].lower()]
    if q:timeout.update(q)
    else:clean.append(y)
 assert all(len(b)==200 for b in p.values())
 o=compare(p)
 def split(rows,key):
    s=defaultdict(list)
    for g in rows:s[str(g[key])].append(g['point'])
    return {k:[len(v),mean(v)] for k,v in s.items()}
 m=o['ci'][0];n=len(v)//2;r=len(family)
 half=1.96*(r/(r-1)*sum((sum(t)-m*len(t))**2 for t in family.values()))**.5/n
 leave={k:(m*n-sum(t))/(n-len(t)) for k,t in family.items()}
 o.update(wdl=[sum(g['point']==x for g in v) for x in [1,.5,0]],n=n,timeout=timeout,clean=mean(clean),strata={c:split(v,c) for c in ['first','white','lane','quarter','month','half']},family=dict(n=r,ci=[m-half,m+half],leave=leave),points=p)
 return o
def run():
 import score,clockcheck
 score.here=clockcheck.here=R
 score.read=clockcheck.read=read19;score.put=save19;score.side=side19
 target=[];clocks={};ledger=defaultdict(list);out={};times=defaultdict(list)
 for name,e in read19('entrants.json').items():
    if e['contrast']=='conditional' and not read19('gate.json')['run']:continue
    a=e['fit'];k=e['contrast']
    z=score.raw(name,target);clocks[name]=clockcheck.clock(name)
    times[k].append(z['clock'])
    for lane in range(5):
        d=R/'games'/(name+'-'+str(lane));meta=json.loads((d/'run.json').read_bytes())
        cfg=meta['config'];book=read19(Path(cfg['book']).relative_to('E19'))['records_selected']
        assert cfg['models']==e['models']
        for b in range(0,len(meta['order']),10):
            text=(d/f'b{b:03}/manager.log').read_text()
            games=re.findall(r'^Finished game (\d+) \((\w+) vs (\w+)\): (\S+) \{(.*?)\}',text,re.M)
            assert len(games)==20
            for t,(num,w,h,result,reason) in enumerate(games):
                assert int(num)==t+1 and not re.search('crash|illegal|disconnect|stall',reason,re.I)
                point={'1-0':1,'0-1':0,'1/2-1/2':.5}[result];white=w=='Janus'
                i=meta['order'][b+t//2]
                ledger[k].append(dict(fit=a,index=i,family=book[i]['family'],month=book[i]['month'],lane=lane,first=games[0][1]=='Janus',white=white,point=point if white else 1-point,reason=reason,wave=name,quarter=int(name[1:])%48//12,half=e['start']))
                if t%2:assert z['scores'][i]==(ledger[k][-2]['point']+ledger[k][-1]['point'])/2
 for k,v in ledger.items():
    o=aggregate(k,v)
    o['think']=[]
    for j in [0,1]:
        h=[z[j] for z in times[k]];n=sum(t['n'] for t in h)
        o['think'].append([n,sum(t['elapsed'] for t in h),sum(t['nodes'] for t in h),sum(t['depth']*t['n'] for t in h)/n])
    out[k]=o
 judge=base/'out/p19judge.exe'
 sp.run(['clang++','-std=c++20','-O2','-DCORE_PORTABLE','E12/audit/games.cpp','-o',judge],check=True)
 sp.run([judge],input='\n'.join(target)+'\n',text=True,check=True)
 save19('results/clocks.json',clocks);save19('results/ledger.json',ledger);save19('results/strength.json',out)
if __name__=='__main__':run()
