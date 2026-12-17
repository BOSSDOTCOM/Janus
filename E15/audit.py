"""Secondary clock checks and decomposition from raw blocks."""
from score import *
from contrasts import obs,loss,pos
from train15 import eligible, tg, prior, dot, facts,clip
def clocks(name):
 meta=read('results/'+name+'.json')
 tc,inc=map(float,read('config/'+name+'-0.json')['limits'][0][3:].split('+'))
 games=0; residual=[]; outliers=Counter(); n=0; missing=0
 for q in sorted((here/'games').glob(name+'-*/b*/games.pgn')):
    for g in q.read_text().split('[Event ')[1:]:
        games+=1
        times=[tc,tc]
        for j,tag in enumerate(re.findall(r'\{([^}]*)\}',g)):
            if tag=='book':continue
            v=re.search(r'([\d.]+)s, tl=(-?[\d.]+)s, latency=(-?[\d.]+)s',tag)
            if not v:missing+=1;continue
            used,left,latency=map(float,v.groups())
            err=left-times[j%2]+used-inc
            residual.append(abs(err))
            if abs(err)>.0021:outliers[round(err,3)]+=1
            times[j%2]=left;n+=1
 assert games==2*meta['n']
 return dict(games=games,n=n,missing=missing,expected=meta['tags'],median=st.median(residual),worst=max(residual),over2ms=sum(outliers.values()),common=outliers.most_common(4))
def mechanism(a):
 rows=obs(a)
 raw=[];change=[]; n=0
 for r,e in zip(rows,sample(a)):
    for m in 'HK':
        for k in '3456':
            z=r['q'][m][k]['iters'][-1]
            b=board(e['moves']);side=b.turn
            for u in z['pv']:b.push_uci(u)
            if z['kind']!='cp' or b.is_game_over(claim_draw=True):continue
            t=facts(b,side);core=dot(t[:4],[1,2,6,5])
            val=core+(dot(prior[4:],t[4:]) if m=='H' else 0)
            assert clip(val)==z['score'],(a,m,k,e['game'],val,z)
            n+=1
    x,y,z,w=[pos(r,m,k) for k in [4,5] for m in 'HK']
    u=r['labels']['60000']['forced']
    raw.append(u[x]['cp']-u[y]['cp']-u[z]['cp']+u[w]['cp'])
    change.append((x!=y,z==y,w==x))
 return dict(static=n,uncapped=st.mean(raw),spread=[min(raw),max(raw)],agreedLater=sum(t and c for t,b,c in change),
    lengths=Counter('early' if len(r['moves'])<=20 else 'middle' if len(r['moves'])<41 else 'late' for r in sample(a)[:len(rows)]))
def learn(a):
 obs0=obs(a);cases=read('results/'+a+'.json')['cases']
 d=Counter()
 for c,r in zip(cases,obs0):
    if not c['applicable']:continue
    teacher=loss(r,c['a'])-loss(r,c['b'])
    if c['pred']<0:
        d['forecast']+=1
        if teacher>=25:d['wanted']+=1
        if c['switched']:
            d['correct' if teacher>=25 else 'damage' if teacher<=-25 else 'uncertain']+=1
        if c['actual']!=None and c['actual']>0 and c['reply']:d['undo']+=1
    if teacher>=25 and pos(r,'H',4)==c['b']:d['repair']+=1
 return d
def costs():
 sel=read('training/selection.json');q={}
 s=[read(f'screen/{i:04}.json')['seconds'] for i in range(5000)]
 for g in ['R','T']:
    z=[read(f'label/{i:04}.json') for i in sel[g]]
    a,b=(0,sel['R'][-1]+1) if g=='R' else (sel['R'][-1]+1,sel['pool'][-1]+1)
    bad=[r for r in z if tg(r)<=-25 and r['moves'][0]==r['free3']['move']]
    q[g]=dict(screen=sum(s[a:b]),screenN=b-a,label=sum(r['labelSeconds'] for r in z),
       teacher=sum(t['n'] for r in z for u in ['teacher','early'] for t in r[u].values()),disagree=len(bad),repair=sum(r['free4']['move']==r['moves'][1] for r in bad))
 q['allScreen']=sum(s)
 for a in ['m1','m2','pilot','l1','l2']:
    z=obs(a)
    q[a]=dict(seconds=sum(t['ordinary'] for t in z),analyst=sum(t['analyst'] for t in z),
        nodes=sum(t['n'] for r in z for v in r['labels'].values() for t in [v['free'],*v['forced'].values()]))
 return q
if __name__=='__main__':
 z=dict(clocks={n:clocks(n) for n in frozen+learned},mechanism={a:mechanism(a) for a in ['m1','m2']},learn={a:learn(a) for a in ['l1','l2']},costs=costs())
 print(z)
 put('check/audit.json',z)
