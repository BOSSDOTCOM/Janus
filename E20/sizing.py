"""Budget evidence and contract builder. Cannot change the candidate selector."""
from validation import *
from stats20 import limits
def learning():
 d={}
 risk=obj('pilot/control.json')
 rates=obj('pilot/rates.json')
 for a in ('pilot0','pilot1'):
    for name in families:
        z=obj(picked(a,name).parent/'done.json')
        assert z['examples']==obj('derived/'+a+'.json')['derived']['accepted']
        assert z['pred']['quiet']['mse']<risk['zero']['quiet']['mse']
        assert z['pred']['all']['mse']<risk['zero']['all']['mse']
        if name.startswith('N'):
            assert z['pred']['quiet']['mse']<risk['material']['quiet']['mse']
            assert z['pred']['quiet']['mse']<=1.03*z['6']['quiet']['mse']
        assert z['pred']['max']<=15
        pts=[]
        for div in [16,4,1]:
            t=z if div==1 else obj('pilot/'+f'{a}-{name}-d{div}-curve-{rates[name]}/done.json')
            n=t['examples']
            charged=sum(v['opt_s'] for v in t['records']) if name.startswith('N') else t['seconds']
            visits=12*n if name.startswith('N') else n*t['records'][-1][0]
            for v in ['1','6','pred'] if name.startswith('N') else ['pred']:
                metrics=t[v]
                pts.append(dict(div=div,epoch=32 if name[0]!='N' else 12 if v=='pred' else int(v),n=n,
                    quiet=metrics['quiet']['mse'],all=metrics['all']['mse'],cp=metrics['quiet']['mae'],noisy=metrics['tactical']['mse'],
                    outcome=metrics['outcome'],float=metrics['float']['mse'],max=metrics['max'],error=metrics['mae'],
                    fullFit=t['seconds'],perSecond=visits/charged))
        d[a+'/'+name]=pts
 for k in ['N64','Terms']:
    m=obj(f'pilot/pilot0-{k}-d1-shuffle-{rates[k]}/done.json')
    assert m['pred']['quiet']['mse']>risk['material']['quiet']['mse']
 put('checks/learning.json',d)
 return d
def summarize():
 d=learning()
 print('name, loss ablation over exposures, full 1 vs 6 vs 12, all, error, fit time')
 def g(k,v,i=-1):return round(.5*sum(d[a+'/'+k][i][v] for a in ['pilot0','pilot1']),6)
 for k in families:
    print(k,*[g(k,'quiet',i) for i in ([-7,-4,-3,-2,-1] if k[0]=='N' else [-3,-2,-1])],g(k,'all'),g(k,'error'),g(k,'fullFit'))
def contract_setup():
 z=obj('qualification/winners.json')
 assert z['matches']==1400 and obj('checks/qualification-replay.json')['games']==1400
 assert obj('checks/reserved.json')['fits']==24
 assert obj('checks/reserved.json')['positions']==1050000
 assert obj('checks/reserved.json')['opens']==200
 linear='Linear4' if z['Neural']=='N64K' else 'Linear1'
 data=dict(fits=24,starts=200,queries=1050000,effort=3072,limit=14400,headroom=600,indexReserve=300,
    random=209692,clock='0.5+0.006',demonstrator='f00',policy=obj('qualification/update.json')['pick'],
    seeds={'f%02d'%i:random.Random('Janus E20 / seed / '+str(i)).getrandbits(63) for i in range(24)},
    trainers={k+'.exe':sha(O/(k+'.exe')) for k in ['train','ridge','prepare','predict']})
 for k in ['Neural','Additive','MatchedLinear']:
    name=linear if k=='MatchedLinear' else z[k]
    data[k]=dict(name=name,steps=12 if k=='Neural' else 32,setting=obj('pilot/rates.json')[name])
 assert len(set(data['seeds'].values()))==data['fits']
 put('contract.json',data)
 print({k:v for k,v in data.items() if k not in ['seeds','trainers']})
if __name__=='__main__':globals()[sys.argv[1]]()
