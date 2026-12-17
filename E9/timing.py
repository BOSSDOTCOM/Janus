from control import controls,batches
from analysis import *
assert __debug__
def main():
 obj=select()
 results=[];grid=[];check=[];matched=[]
 for arm in names:
    data={k:load(raw/(arm+k+'.csv')) for k in ('4','5','6','ray','alt','grid')}
    data['5'].update(data['grid'])
    for i in (0,1):
        for tag in ('main','bridge','memory','4grid','5grid','6grid','raygrid','altgrid'):
            stem=arm+tag+str(i)
            path=raw/(stem+'.csv')
            sample=tag[:-4] if tag.endswith('grid') else '5'
            games=defaultdict(Counter)
            for r in rows(path):
                m=int(r['method']);g=r['game']
                v=data[sample][m if m!=200 else 0][g]
                assert all(int(r[k])==int(v[k]) for k in ('n','value','key')),(stem,m,g)
                if int(r['round'])<0:continue
                if sample!='5' or tag.endswith('grid'):
                    games[m][g]+=int(r['ns'])
                elif r['kind']=='AB':
                    games[r['label']][g]+=int(r['ns'])
            if tag.endswith('grid'):
                for m,x in games.items():
                    grid.append(dict(sample=arm+sample,layout=i,m=m,n=len(x),ms=sum(x.values())/2e6,
                        vsZero=pct(sum(games[0].values()),sum(x.values())),
                        vsTable=pct(sum(games[8].values()),sum(x.values()))))
                continue
            check.append(dict(name=stem,**controls(path)))
            blocks=batches(path)
            a,b=games['A'],games['B']
            assert set(a)==set(b) and len(a)==256
            va,vb=[[d[g]/4e6 for g in sorted(a)] for d in (a,b)]
            stat=compare(va,vb)
            for g,u,v in zip(sorted(a),va,vb):matched.append(dict(name=stem,game=g,a=u,b=v))
            passes=[[[blocks[str(r),str(j),'AB'][k] for j in range(32)] for k in [0,1]] for r in [0,1]]
            totals=[[mean(v) for v in zip(passes[0][k],passes[1][k])] for k in [0,1]]
            x,y=map(sum,totals)
            l,h=ci(*totals)
            p0,p1=[pct(*map(sum,pair)) for pair in passes]
            results.append(dict(name=stem,msA=x,msB=y,save=pct(x,y),blockLo=l,blockHi=h,pass0=p0,pass1=p1,**stat))
 for i in (0,1):check.append(dict(name='cal'+str(i),**controls(raw/f'cal{i}.csv')))
 save('timing',results);save('controls',check);save('grid',grid);save('wallpairs',matched)
 print(len(results),'paired comparisons',sum(1 for c in check if c['qualified']),'qualified controls')
 for t in results:print(t['name'],*[round(t[z],3) for z in ['msA','msB','save','lo','hi','blockLo','blockHi','pass0','pass1','looMin','looMax']])
if __name__=='__main__':main()
