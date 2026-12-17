"""Reconstruct data lineage and analytic contrasts without using training or estimand routines."""
from core15 import *
from features import side as feature_row
from collections import defaultdict,Counter
def placement(b):
 return min(t.board_fen() for v in (b,b.mirror()) for t in (v,v.transform(chess.flip_horizontal)))
def disjoint(z,gids,prefixes,roots):
 assert z['game'] not in gids
 assert tuple(z['moves'][:6]) not in prefixes
 assert placement(chess.Board(z['fen'])) not in roots
def roster():
 ids=set();prefix=set();roots=set();participants=set();families=defaultdict(set)
 for loc,arms in [(home,'train test dev rep'),(root14,'pilot main second'),(base/'E12','clockbook openings')]:
    for arm in arms.split():
        for z in json.load(open(loc/(arm+'.json')))['records_selected']:
            ids.add(z['game']);prefix.add(tuple(z['moves'][:6]));roots.add(placement(chess.Board(z['fen'])))
 n=0;positions={};past=set();within=0
 for f in sorted((here/'data').glob('*.json')):
    for z in json.load(open(f))['records_selected']:
        disjoint(z,ids,prefix,roots)
        assert len(z['players'])==2 and not participants.intersection(z['players'])
        participants.update(z['players']);n+=1
        ids.add(z['game']);prefix.add(tuple(z['moves'][:6]))
        b=chess.Board()
        for move in z['moves']:
            if b.ply()>=8:past.add(b.board_fen())
            b.push_uci(move)
        assert b.fen()==z['fen'] and b.is_valid() and not b.is_game_over(claim_draw=True)
        key=placement(b);roots.add(key)
        positions[b.board_fen()]=f.stem;families[z['family']].add(f.stem)
 p=dict(assigned=n,players=len(participants),families=len(families),sharedFamilies=sum(len(v)>1 for v in families.values()),
        rootInPrefix=Counter(positions[t] for t in positions.keys()&past))
 put('check/lineage.json',p)
 print(p,flush=True)
def rawdiff(t):
 a,b=t['moves']
 return t['teacher'][a]['cp']-t['teacher'][b]['cp']
def checklabel(t,z):
 assert t['game']==z['game']
 b=board(z['moves'])
 for i,m in enumerate(t['moves']):
    assert m==t['a'][i]['move']
    for k in ('early','teacher'):
        d=t[k][m];assert d['pv'][0]==m
        v=b.copy()
        for u in d['pv']:v.push_uci(u)
    for key,path in [('raw',[m]),('leaves',t['a'][i]['iters'][-1]['pv'])]:
        u=b.copy()
        for v in path:u.push_uci(v)
        a=feature_row(u,b.turn);c=feature_row(u,not b.turn)
        assert [x-y for x,y in zip(a,c)]==t[key][i]
 for m,k in [('F','raw'),('B','leaves')]:
    assert t[m]==[u-v for u,v in zip(*t[k])]
    assert all(u==0 for u in [t['F'][0]])
def fitcheck():
 src=sample('train')
 sel=read('training/selection.json')
 eligible=[];priority={}
 scale=[0,1,3,4,7,2,9,9,6,6,3,8,4,8,4,2,5,0]
 parent=data('models.json')['D']['w']
 models=read('weights.json')
 assert models['Parent']==parent
 blocked=set(read('check/prefix.json')['blocked'])
 for i,z in enumerate(src):
    if i in blocked:continue
    t=read(f'screen/{i:04}.json')
    if t.get('quiet') and t['gap']<=150:
        eligible.append(i)
        priority[i]=sum((r*x)**2 for r,x in zip(scale,t['B']))/(5+t['gap'])**2
 assert eligible[:1000]==sel['R']
 assert sorted(eligible[1000:2500],key=lambda i:-priority[i])[:1000]==sel['T']
 for group in 'RT':
    rows=[]
    for i in sel[group]:
        t=read(f'label/{i:04}.json')
        checklabel(t,src[i])
        a,b=t['moves'];v=rawdiff(t)
        if abs(v)>=12 and (t['early'][a]['cp']-t['early'][b]['cp'])*v>0:rows.append((t,min(125,max(-125,v))))
    for mode in ('F','B'):
        w=models[mode+group]
        value=sum((sum(a*b for a,b in zip(w,t[mode]))-g)**2 for t,g in rows)
        value+=sum((45*(u-v)/r)**2 for r,u,v in zip(scale,w,parent) if r)
        fit=read('training/fit.json')[mode+group]
        assert fit['used']==len(rows) and abs(fit['objective'][-1]-value)<.0001
    print(group,len(rows),'label lineage, signed margins and objective pass',flush=True)
def independent():
 for a in ['m1','m2','l1','l2']:
    result=read('results/'+a+'.json')
    src=sample(a);diff=[]
    for i,p in enumerate(sorted((here/'scan'/a).glob('*.json'))):
        r=json.load(open(p));assert r['game']==src[i]['game']
        t=r['labels']['60000']['forced']
        mx=max(x['cp'] for x in t.values())
        def util(model,d):
            u=r['q'][model][str(d)]['move']
            return max(mx-300,t[u]['cp'])
        if a.startswith('m'):
            diff.append((util('K',5)-util('K',4))-(util('H',5)-util('H',4)))
        else:diff.append(util('BT',3)-util('FT',3))
    expected=result['contrast']['HK']['45'] if a.startswith('m') else result['effects']['BTFT']['3']['delta']
    assert len(diff)==result['n'] and abs(sum(diff)/len(diff)-expected[0])<1e-8
    print(a,'independent contrast',sum(diff)/len(diff))
if __name__=='__main__':
 roster()
 if 'books' not in sys.argv:fitcheck();independent()
