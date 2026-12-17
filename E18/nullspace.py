"""Exploratory. Derive response-invariant rows, independently replay arithmetic with them removed."""
from train import *
def run():
 # Rational penalty and delta are irrelevant if no legal one-coordinate move can change x.w
 U=[j for j,r in enumerate(radius) if len(range(prior[j]-2*r,prior[j]+2*r+1))>1]
 results={};counts=Counter()
 for a in rd('selection.json')['fits']:
    results[a]={}
    for k in ['Shallow','Stable']+(['Deep'] if a in rd('selection.json')['long'] else []):
        rows,fs=records(a,k);times=defaultdict(float)
        for task in (['core','long'] if len(fs)>3 else ['core']):
            for e in events(task,a,k):
                if e['event']=='answer':times[e['i']]+=e['price']
        for f in fs:
            keep=[];paid=0;n=0;admit=0
            for t in rows[:f['n']]:
                if not t['hi'] and not t['lo']:continue
                r=t['r'];x=r['B']
                if all(x[j]==0 for j in U):
                    paid+=times[t['i']];n+=1;admit+=int(t['ok'])
                    if f['deadline']==900000 and k=='Stable' and t['ok'] and x.count(0)==len(x):
                        # Check independent definitions using piece maps, EP legality and bit masks directly.
                        b=board(r['path']);leaves=[]
                        for q in r['old']:
                            h=b.copy()
                            for m in q['it']['pv']:h.push(h.parse_uci(m))
                            leaves.append(h)
                        u,v=leaves
                        if u.piece_map()!=v.piece_map():counts['different']+=1
                        elif (u.turn==v.turn and u.clean_castling_rights()==v.clean_castling_rights() and set(u.generate_legal_ep())==set(v.generate_legal_ep())):counts['same']+=1
                        else:counts['rights']+=1
                elif t['ok']:keep.append(dict(B=x,ok=True,target=t['target']))
            assert collect.fit(keep)==f['w'] and len(keep)+admit==f['retained']
            results[a][k+str(f['deadline']//1000)]=dict(queriesSavedMs=paid,admissions=admit,positions=n)
        del rows
 print('structural',counts,flush=True)
 z=rd('results/collisions.json')['n']
 assert counts==Counter(same=z['state'],different=z['distinct'],rights=z['placement'])
 for k in ['Shallow60','Stable60','Deep60','Shallow900','Stable900','Deep900']:
    v=[u[k] for u in results.values() if k in u]
    print(k,len(v),[st.mean(u[h] for u in v) for h in ['positions','admissions','queriesSavedMs']],flush=True)
 write18('results/nullspace.json',dict(coordinates=U,counts=counts,byFit=results))
if __name__=='__main__':run()
