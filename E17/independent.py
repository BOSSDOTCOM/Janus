from core import *
import re
def holdout(a):
 from examine17 import obs17 as observations,names17
 idx=read17('map.json')
 for i,(r,t) in enumerate(zip(observations(a),book17(a))):
    assert r['game']==t['game']
    assert sorted(r["q"])==names17(a)
    b=board(t['moves']);chosen=set(u['move'] for v in r['q'].values() for u in v.values())
    for k in r['labels'].values():
        for m,v in k['forced'].items():
            assert v['pv'][0]==m
            z=b.copy(stack=False)
            for u in v['pv']:z.push_uci(u)
        assert chosen<=set(k['forced']) and k['free']['pv'][0] in k['forced']
    for u in r['q'].values():
        for q in u.values():validate(b,q)
 if a=='val':return
 saved=read17('results/'+a+'.json')
 for name,(t,c) in read17('entrants.json')['matches'].items():
    y=[]
    for r in observations(a):
        scores={key:d['cp'] for key,d in r['labels']['60000']['forced'].items()}
        def score(m):return max(max(scores.values())-300,scores[r['q'][m]['20']['move']])
        y.append(sum(score(group[t])-score(group.get(c,c)) for group in idx.values())/3)
    u=sum(y)/len(y)
    h=2.498*(sum((v-u)**2 for v in y)/(len(y)*(len(y)-1)))**.5
    assert max(abs(v-w) for v,w in zip([u,u-h,u+h],saved['contrasts'][name]['ci']))<1e-9
 print('independent 20 ms',a)
def gamecheck():
 for k,parts in read17('entrants.json')['blocks'].items():
    records=read17('results/ledger-'+k+'.json');z=read17('results/games.json')[k]
    n=0;hist=[0]*5;wdl=[0]*3
    variances=[]
    for name in parts:
        points=[]
        for file in sorted((root17/'games').glob(name+'-*/b*/games.pgn')):
            p=file.read_text();headers=re.findall(r'^\[White "(.*?)"\]\n\[Black "(.*?)"\]\n\[Result "(.*?)"\]',p,re.M)
            assert headers and len(headers)%2==0
            for j,(a,b,result) in enumerate(headers):
                pts={'0-1':0,'1/2-1/2':1,'1-0':2}[result]
                if a=='Control':pts=2-pts
                if j%2:hist[pts+first]+=1;points.append((pts+first)/4)
                else:first=pts
                assert records[n]['win']==pts/2
                n+=1;wdl[2-pts]+=1
        size=len(points)
        assert size==(50 if k=='slow' else 500)
        variances.append((sum(q*q for q in points)-sum(points)**2/size)/(size*(size-1)))
    assert n==len(records) and z['hist']==hist and z['wdl']==wdl
    n//=2
    p=sum(i*x for i,x in enumerate(hist))/(4*n)
    se=math.sqrt(sum(variances))/3
    assert abs(z['score'][1]-(p-(1.96 if k=='slow' else 2.498)*se))<1e-10
    print('raw PGN independent',k,n,hist,p,se)

if __name__=='__main__':
 for k in sys.argv[1:]:
    if k=='games':gamecheck()
    else:holdout(k)
