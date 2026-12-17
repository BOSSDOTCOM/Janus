"""Adversarial reconstruction. Use controller logs, two judges and a distinct bootstrap."""
from common import *
from collections import Counter
import math,re
def audit():
 pin(8)
 sp.run(['clang++','-std=c++20','-O2','-DCORE_PORTABLE','E12/audit/games.cpp','-o','out/judge13.exe'],check=True)
 games=[]
 for name,a in data('tournaments.json').items():
    folder=home/'games'/name
    cfg=data('config/'+name+'.json')
    assert cfg==data('games/'+name+'/run.json')['config']
    h,g=gameset(folder)
    assert h['pairs']==a['pairs']
    raw=[]
    for p in sorted(folder.glob('b*/manager.log')):
        info=re.findall(r'^Finished game (\d+) \((\w+) vs (\w+)\): (\S+) \{(.*?)\}',p.read_text(),re.M)
        raw+=sorted(info,key=lambda v:int(v[0]))
    bins=Counter();points=[]
    for j,(_,w,b,r,reason) in enumerate(raw):
        v={'1-0':2,'0-1':0,'1/2-1/2':1}[r];v=v if w=='Janus' else 2-v
        if j%2:points.append((v+u)/4);bins[v+u]+=1
        u=v
        fault=bool(re.search('illegal|time|crash|disconnect|stall',reason,re.I))
        games.append(('*' if fault else r)+' '+' '.join(g[j]['moves']))
    assert a['score']==st.mean(points) and a['penta']==[bins[i] for i in range(5)] and len(raw)==len(g)
    print(name,len(g),a['wdl'],bins)
    if name=='main':
        rng=random.Random(791)
        dist=sorted(sum(points[rng.randrange(len(points))] for _ in points)/len(points) for _ in range(40000))
        print('independent interval',dist[499],dist[39499], 'point',st.mean(points))
        assert abs(dist[499]-a['interval'][1])<0.01 and abs(dist[39499]-a['interval'][2])<0.01
 sp.run(['out/judge13.exe'],input='\n'.join(games)+'\n',text=True,check=True)
 for arm in ['test','rep']:
    expected=data(arm+'40000.json')
    for k in 'ACDEFG':
        losses=[]
        for j in range(len(expected[k+'time']['loss'])):
            z=data(f'scan/{arm}/{j}.json')
            s=z['labels']['40000']['forced']
            r=z['tests'][k]
            losses.append(sum(min(500,max(p['cp']-s[r[l]['move']]['cp'] for p in s.values())) for l in ['r','t'])/2)
        assert losses==expected[k+'time']['loss']
        print(arm,k,st.mean(losses))
 for p in sorted((home/'back').glob('*.json')):
    r=json.loads(p.read_bytes())
    for k,v in r['sweep'].items():
        assert max(min(a+int(k)*b for a,b in d.values()) for d in r['tree'].values())==v['reduced']['iters'][-1]['score']
 print('PASS independent decisions, game totals, pair statistics, reduced envelopes')
if __name__=='__main__':audit()
