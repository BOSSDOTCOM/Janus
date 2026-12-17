"""Direct log statistics, separate C++ judge and root-level checks."""
from contest import *
from features import both
pin(10)
def audit():
 sp.run(['clang++','-std=c++20','-O2','-DCORE_PORTABLE','E12/audit/games.cpp','-o','out/judge14.exe'],check=True)
 tasks=[]
 for name in series:
    gs=loadset(name);r=get('results/'+name+'.json')
    raw=[]
    for p in sorted((root14/'games').glob(name+'-*/b*/manager.log')):
        u=re.findall(r'^Finished game (\d+) \((\w+) vs (\w+)\): (\S+) \{(.*?)\}',p.read_text(),re.M)
        raw.extend(sorted(u,key=lambda s:int(s[0])))
    assert len(gs)==len(raw)
    x=[];bins=Counter()
    for i,((_,w,b,z,why),g) in enumerate(zip(raw,gs)):
        v={'1-0':2,'0-1':0,'1/2-1/2':1}[z]
        if w!='Janus':v=2-v
        if i%2:bins[v+prev]+=1;x.append((v+prev)/4)
        prev=v
        bad=re.search('illegal|time|stall|disconnect|crash|connection',why,re.I)
        tasks.append(('*' if bad else z)+' '+' '.join(g['moves']))
    assert [bins[j] for j in range(5)]==r['penta']
    mean=sum(x)/len(x)
    sd=((sum(v*v for v in x)-len(x)*mean*mean)/(len(x)-1)/len(x))**.5
    assert abs(r['score']-mean)<1e-10 and abs(r['interval'][0]-(mean-r['z']*sd))<1e-10
    print(name,len(gs),mean,round(sd,6),flush=True)
    if name=='DC':
        rng=random.Random(119)
        y=sorted(sum(rng.choices(x,k=400))/400 for _ in range(30000))
        print('alternate bootstrap',y[749],y[29249])
 sp.run(['out/judge14.exe'],input='\n'.join(tasks)+'\n',text=True,check=True)
 for arm in ('main','second'):
    q=get(arm+'Summary.json')
    for key in ('t','n','d','deep','more','twice'):
        counts=[0,0]
        for f in sorted((root14/'probe').glob(arm+'*.json')):
            v=json.load(open(f));t=v['tests'];z=v['labels']['60000']['forced']
            gap=z[t['C'][key]['move']]['cp']-z[t['D'][key]['move']]['cp']
            counts[0]+=gap>=100;counts[1]+=gap<=-100
        assert counts==[q[key]['summary'][k] for k in ['Dbad','Cbad']]
 for k in ['win','draw','loss','june']:
    r=get('example/'+k+'.json')
    for m,h in r['continuations'].items():
        b=board(r['path']+[m]+h['line']);assert b.result(claim_draw=True)==h['result']
 print('forced outcomes, continuations pass')
def checks():
 seen=set();names=set();starts=set()
 for arm in ('pilot','main','second'):
    for r in book(arm):
        b=board(r['moves']);assert b.fen()==r['fen']
        assert b.board_fen() not in seen and r['game'] not in names and tuple(r['moves'][:6]) not in starts
        names.add(r['game']);starts.add(tuple(r['moves'][:6]))
        for c in [b,b.mirror()]:seen.update((c.board_fen(),c.transform(chess.flip_horizontal).board_fen()))
 for arm in ('train','dev','test','rep'):
    for r in data(arm+'.json')['records_selected']:
        assert board(r['moves']).board_fen() not in seen and r['game'] not in names and tuple(r['moves'][:6]) not in starts
 print('E13/E14 disjoint selected placements and first six moves, E14 records',len(names))
 p=get('plan.json')
 for i in range(64):
    r,f=divmod(i,8)
    t=sum(c for c,m in zip(p['weights'],p['masks']) if m&(1<<i))
    assert t==5*(7-abs(f-3.5)-abs(r-3.5))+18*(r!=0)
 print('mask proof pass')
for f,h in get('pins.json').items():
 if Path(f).exists():assert sha(Path(f))==h,f
checks()
if 'quick' not in sys.argv:audit()
