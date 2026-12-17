"""Analysis locked at design. No estimate until after the evidence lock."""
from stats20 import *
def components(paired_rows,attr):
 values=defaultdict(list)
 for q in paired_rows:values[q[attr]].append(q['points'])
 n=len(paired_rows)
 mu=stats.fmean(q['points'] for q in paired_rows)
 return dict(n=len(values),se=(sum((sum(v)-len(v)*mu)**2 for v in values.values())*len(values)/(len(values)-1))**.5/n,
    rates={str(k):[len(v),stats.mean(v),(n*mu-sum(v))/(n-len(v))] for k,v in values.items()})
def one(games,fits,starts):
 assert len(games)==2*fits*starts
 groups=defaultdict(lambda:defaultdict(dict));summary=[]
 for a,b in zip(games[::2],games[1::2]):
    assert all(a[k]==b[k] for k in ['fit','index','lane','wave','tag','family','month','first','contrast'])
    assert a['white']!=b['white'] and a['slot']+1==b['slot']
    fit=a['fit'];i=a['index'];assert int(fit[1:])==i//starts
    assert i not in groups[fit]
    for y in [a,b]:groups[fit][i]['w' if y['white'] else 'b']=y['point']
    summary.append(dict(points=.5*(a['point']+b['point']),fit=fit,family=a['family'],index=i,tag=a['tag'],
        lane=a['lane'],wave=a['wave'],quarter=a['wave']//24,month=a['month'],first=a['first'],eligible=not(a['timeLoss'] or b['timeLoss'])))
 z=paired(groups,fits,starts);z['points']={a:{i:sum(g.values())/2 for i,g in x.items()} for a,x in groups.items()}
 z['checks']={k:components(summary,k) for k in ['family','lane','quarter','wave','month','first','fit']}
 assert abs(z['checks']['fit']['se']-z['protected']['sd']/math.sqrt(fits))<1.e-11
 z['flags']=Counter(int(2*q['point']) for q in games if q['timeLoss'])
 z['cause']=Counter(q['reason'] for q in games)
 z['withoutFlagPairs']=stats.fmean(stats.fmean(p['points'] for p in summary if p['fit']==fit and p['eligible']) for fit in groups)
 z['colors']={str(side):stats.fmean(q['point'] for q in games if q['white']==side) for side in (True,False)}
 z['clock']=[]
 for p in (0,1):
    table=Counter()
    for q in games:table.update(q['metrics'][p])
    z['clock'].append(dict(raw=table,depth=table['depth']/table['n'],nodes=table['node']/table['n'],time=table['time']/table['n'],nps=1000*table['node']/table['time']))
 z['jitter']=[(q['tag'],q['slot'],q['incidence']) for q in games if q['incidence']]
 z['effect']=[label(z['protected'],margin) for margin in (0,10)]
 return z
def label(result,margin):
 u=advantage(margin)
 return 'superior' if result['lower']>.5+u else ('inferior' if result['upper']<.5-u else 'unresolved')
def evaluate():
 assert (R/'lock-evidence.json').exists()
 vals=obj('checks/protected-ledger.json')
 result={}
 for k in ['H','Additive']:
    r=one([q for q in vals if q['contrast']==k],24,200)
    result[k]=r
    print(k,r['protected'],r['wdl'],r['bins'],r['flags'],r['effect'],flush=True)
 put('results/games.json',result)
def fixture():
 games=[]
 for f in range(24):
    for i in range(200):
        for j in range(2):
            games.append(dict(fit='f%02d'%f,index=i+200*f,lane=i%5,wave=f*4+i//50,tag=str(f),family=str(i%6),slot=2*i+j,white=j==1,
                contrast='H',reason='finished',timeLoss=False,incidence=[],month=f%4,point=((i+f+j)%3)/2,first=i%2,metrics=[dict(n=1,node=3,time=2,depth=5)]*2))
 z=one(games,24,200)
 assert z['protected']['mean']==.5 and z['wdl']==[3200]*3 and z['effect']==['unresolved']*2
 assert label({'lower':.521,'upper':.601},10)=='superior'
 put('checks/match-inference.json',z['protected'])
if __name__=='__main__':globals()[sys.argv[1]]()
