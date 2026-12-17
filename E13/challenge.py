"""Post-registration diagnostics. No eligibility for promotion."""
from features import *
from fit import vector
def main():
 models=data('models.json')
 # Independent reconstruction of each generator step by enumerating integer changes.
 z=data('pairs.json')
 from fit import fit
 prior=[1,2,3,5,12,3,28,17,-13,-10,4,14,-4,-12,-6,-1,-9,0]
 scale=[0,1,2,2,6,2,0,7,5,5,2,6,3,6,4,1,5,0]
 terms=[];radii=[]
 for candidates in data('discovery.json'):
    n=len(terms)
    rows0=[t for t in z if t['i']<240]
    w=fit(rows0,prior+[0]*n,scale+radii,terms)['w']
    R=[t['gap']-sum(a*b for a,b in zip(vector(t,terms),w)) for t in rows0]
    def gain(i,j):
        def diff(pair):return pair[0][i]*pair[0][j]-pair[1][i]*pair[1][j]
        x=[diff(t['left'])-diff(t['right']) for t in rows0]
        r=1 if max(map(abs,x))>8 else 3
        return max((sum(e*e-(e-k*a)**2 for e,a in zip(R,x))-(45*k/r)**2,i,j,k,r) for k in range(-2*r,2*r+1))
    best=max(gain(i,j) for i,j in itertools.combinations_with_replacement(range(1,18),2) if [i,j] not in terms)
    assert list(best[:4])==candidates[0][:4]
    terms.append(list(best[1:3]));radii.append(best[-1])
    print('term, fit gain, internal validation gain',terms[-1],best[0],candidates[0][4])
 for arm,n in [('test',64),('rep',50)]:
    stats={k:[[],[],[]] for k in models}
    unstable=0;rev=0;common=0;choices=0
    for i in range(n):
        b=board(data(arm+'.json')['records_selected'][i]['moves'])
        t=data(f'scan/{arm}/{i}.json');hi=t['labels']['40000'];lo=t['labels']['12000']
        a,d=[t['tests'][k]['t']['move'] for k in 'AD']
        if a!=d:
            choices+=1
            def gap(l):return l['forced'][d]['cp']-l['forced'][a]['cp']
            unstable+=gap(lo)*gap(hi)<0
            rev+=gap(lo)>0 and gap(hi)<0
        alt={}
        for m in hi['forced']:
            c=b.copy();c.push_uci(m)
            alt[m]=both(c,b.turn)
        root=both(b,b.turn)
        for k,v in models.items():
            point,rank,delta=stats[k]
            point.append(min(500,abs(predict(root,v)-hi['free']['cp'])))
            correct=[];loss=[]
            for m,u in itertools.combinations(alt,2):
                label=hi['forced'][m]['cp']-hi['forced'][u]['cp']
                est=predict(alt[m],v)-predict(alt[u],v)
                if abs(label)<10:continue
                correct.append(0.5 if est==0 else int(label*est>0))
                loss.append(min(500,abs(est-label)))
            if correct:rank.append(st.mean(correct));delta.append(st.mean(loss))
    print(arm,'changed reversals recovered',choices,unstable,rev)
    for k,v in stats.items():print(arm,k,*[round(st.mean(a),3) for a in v],len(v[1]))
 for m in ['A','D','E']:
    a=[data('back/'+p.name)['roots'][m] for p in (home/'back').glob('*.json')]
    print('case',m,'castle better than push, chosen castle, edge',sum(max(z[0]['iters'][-1]['score'] for k,z in r.items() if k.startswith('e1'))>next(z[0]['iters'][-1]['score'] for k,z in r.items() if k in ['h2h4','a2a4']) for r in a),sum(r['free'][0]['move'] in ('e1g1','e1c1') for r in a),sum(r['free'][0]['move'] in ('a2a4','h2h4') for r in a))
 for fam in data('families.json'):
    print('static castle over push',*[fam['e1g1']['scores'][k][0]-fam['h2h4']['scores'][k][0] for k in models])
if __name__=='__main__':
 pin(8)
 main()
