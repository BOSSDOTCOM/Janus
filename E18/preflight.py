"""Final identity, transition, history and launch checks, separate from measured waves."""
from arena18 import *
from train import schedule as training
from audit import identity,catch
from verify import corpus
from verify14 import extra
def preflight():
 import ast,inspect
 import strength,curves,independent
 assert __debug__ and names14['H']==15
 plan=rd('schedule.json')
 for f,h in plan['pins'].items():
    if Path(f).exists():identity(f,h)
    else:assert get('pins.json')[f]==h
 assert json.loads(json.dumps(schedule()))==plan['competition'] and training()==plan['training']
 for f,h in rd('lock-design.json')['hashes'].items():identity(root18/f,h)
 idx=rd('map.json');players=rd('models.json')
 assert len(rd('refresh.json'))==len(rd('receipts.json'))==48
 for f,r in rd('receipts.json').items():
    a,k=Path(f).stem.split('-')
    ev=loadlines(f)
    for q in r['counts']:
        w=next(z['w'] for z in ev if z['event']=='fit' and z['deadline']==q[0])
        m=idx[a][k+str(q[0]//1000)]
        assert players.get(m,prior)==w
 hashes={m:h for m,b,h,t in rd('built/native.json')['items']}
 assert set(hashes)==set(players)==set(rd('aliases.json'))
 signatures=rd('signatures.json')
 for m,h in hashes.items():
    identity(player18(m),h)
    src=(root18/'source'/m/'weights.h').read_text()
    assert list(map(int,re.search(r'W\[18\]=\{(.*?)\}',src)[1].split(',')))==players[m]
    assert len(signatures[m])==20
 with ExitStack() as s:
    c=open18(s,'H')
    witness=[sig(query(c,z['moves'],u)) for z in book17('pilot')[:10] for u in ('depth 3','nodes 15000')]
    assert witness not in signatures.values()
    write18('anchor.json',witness)
 assert not any(v['alias'] for v in rd('entrants.json').values())
 a=Counter()
 for name,(fit,k,i,n) in zip(rd('entrants.json'),schedule()):
    t=rd('entrants.json')[name]
    assert t['fit']==fit and t['contrast']==k and t['models']==[idx[fit].get(m,m) for m in pairs[k]]
    for j in range(5):
        d=rd(f'config/{name}-{j}.json')
        assert d['cpus']==str(2*(j+1)) and d['limits']==(['tc=0.25+0.003'] if k=='bridge' else ['tc=0.5+0.006'])
        assert d['players']==[side18(m,l) for m,l in zip(t['models'],['Janus','Control'])]
        for w in range(*d['slice']):a[fit,k,w,j]+=1
 assert len(a)==9200 and all(v==1 for v in a.values())
 for fit,k,w,j in a:
    if k=='bridge':assert (fit,'parent',w,j) in a
    if k=='parent':assert (fit,'screen',w,j) in a
 if Path(fc).exists():assert 'd7b47e8' in sp.check_output([fc,'--version'],text=True)
 print('pass',len(idx),len(players),len(a),'pairs')
if __name__=='__main__':preflight()
