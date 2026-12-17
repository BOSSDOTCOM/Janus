from pathlib import Path
import sys,subprocess as sp,re,json,math,random,decimal,statistics
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'lab'))
from report import gameset,stats
from collections import Counter
def tests():
 rng=random.Random(382)
 p0=[.3,.1,.3,.1,.2];p1=p0[::-1]
 for p in [p0,p1]:
    d=Counter()
    for _ in range(2000):
        draw=rng.choices(range(5),weights=p,k=400)
        result,n=stats.sequential(draw,p0,p1,400)
        ratio=(1.5)**(draw[:n].count(4)-draw[:n].count(0))
        assert result==('H1' if ratio>=20 else 'H0' if ratio<=.05 else 'open')
        d[result]+=1
    assert d['H0' if p==p1 else 'H1']<140
    print('simulated errors per 2000',d)
 assert abs(stats.rating(.75)-190.84850188786498)<1e-8
 assert stats.rating(0)==stats.rating(1)==None
def main():
 tests()
 x=root/'out/judge12.exe'
 sp.run(['clang++','-std=c++20','-DCORE_PORTABLE','-O2',root/'E12/audit/games.cpp','-o',x],check=True)
 allgames=[];s=json.load(open(root/'E12/summary.json'))['matches']
 s["wall"]=json.load(open(root/"E12/wall.json"))
 for name in sorted(s):
    target=root/'E12'/('matches' if (root/'E12/matches'/name).exists() else 'pilot')/name
    a,g=gameset(target)
    assert a['wdl']==s[name]['wdl']
    j=0;total=0;freq=[0]*5;strikes=0
    for batch in sorted(target.glob('b*/manager.log')):
        games={}
        for l in batch.read_text().splitlines():
            if l.startswith('Finished game '):
                n=int(l.split()[2]);w=l.split('(')[1].split(' vs ')[0]
                r=l.split('): ')[1].split()[0]
                loss=any(k in l.lower() for k in ['illegal','time','stall','disconnect','crash'])
                strikes+=int(loss)
                games[n]=(w,r,loss)
        for n in sorted(games):
            w,r,loss=games[n]
            allgames.append(('*' if loss else r)+' '+' '.join(g[j]['moves']))
            v={'1-0':2,'0-1':0,'1/2-1/2':1}[r]
            v=v if w=='Janus' else 2-v
            if j%2:freq[v+prev]+=1
            total+=v;prev=v;j+=1
    assert total/(2*j)==a['score'] and freq==a['penta']
    if name=='primary':
        # Separate inverse CDF and independent seeded comparison to the reported interval.
        y=[n for n,k in enumerate(freq) for _ in range(k)]
        rng=random.Random(24071)
        effects=sorted(sum(rng.choices(y,k=100))/400 for _ in range(20000))
        print(name,total,j,freq,effects[500],effects[19499],400*math.log10(total/(2*j-total)))
        assert abs(effects[500]-a['bootstrap'][0])<.01 and abs(effects[19499]-a['bootstrap'][1])<.01
    print(name,j,strikes)
 sp.run([x],input='\n'.join(allgames)+'\n',text=True,check=True)
if __name__=='__main__':main()
