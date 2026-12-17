from core import *
from auditfit import solve
from recover import history
def run():
 pin(0);history()
 log={};times=Counter()
 with ExitStack() as s:
    h=open17(s,'H');ctrl=open17(s,'C');d=open17(s,'D')
    for a in 'abc':
        raw=collect.rows16(a)[:1000]
        ix={i:max(int(p.stem) for p in (loc/'lessons'/a).glob('*.json') if int(p.stem)%5==i and json.load(open(p)).get('slot',1000)<1000) for i in range(5)}
        seen=[json.load(open(p)) for p in sorted((loc/'lessons'/a).glob('*.json')) if int(p.stem)<=ix[int(p.stem)%5]]
        times['inspect']+=sum(t['ms'] for t in seen)
        X=[];tied=0
        for r in raw:
            early,deep=r['lab']
            times['lab']+=r['labelms']
            for tier,lab in [('early',early),('deep',deep)]:times[tier]+=sum(x['ms'] for x in lab)
            tied+=sum(t['pv']!=u['it']['pv'] for t,u in zip(r['select'],r['old']))
            if r['ok']:X.append((r['B'],r['target']))
        w=solve(X);assert w==load('training/'+a+'.json')['results']['Frozen']['w']!=prior
        times['fit']+=load('training/'+a+'.json')['results']['Frozen']['ms']
        times['build']+=load('results/bill.json')[a]['arms']['Frozen']['build']
        witness=[]
        for i in [20,231,40,5]:
            t=raw[i];path=t['path']
            r=collect.screen(h,dict(moves=path,game=t['game']))
            assert r['B']==t['B'] and r['moves']==t['moves']
            for x,y in zip(r['old'],t['old']):assert x['it']['pv']==y['it']['pv'] and x['x']==y['x']
            hh,dd,cc=[sig(query(c,path,'depth 3')) for c in (h,d,ctrl)]
            assert hh==dd
            witness.append([i,hh,cc])
        assert any(v!=z for i,v,z in witness)
        log[a]=[len(seen),len(X),tied,w,witness]
        print(a,len(seen),len(X),tied)
 for m in ['H','C','A','SF']:
    assert sha(command(m))==get('pins.json')[str(command(m).relative_to(base))]
 put('history.json',dict(times=times,data=log));print(times)
if __name__=='__main__':run()
