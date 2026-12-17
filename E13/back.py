"""Separate diagnostic build for bounded integer perturbations."""
from features import *
from build import out,src
def perturbed():
 p=out/'back';p.mkdir(exist_ok=True)
 h=(out/'play.h').read_text().replace('science::value(b,model)','science::baseline(b,5)+model*(science::baseline(b,7)-science::baseline(b,5))/8')
 (p/'play.h').write_text(h)
 (p/'uci.cpp').write_bytes((out/'uci.cpp').read_bytes())
 sp.run(['clang++','-std=c++20','-O3','-march=native','-I'+str(src),'-I'+str(home),p/'uci.cpp','-o',p/'back.exe'],check=True)
 return p/'back.exe'
def coeff(b,c):
 a,d=both(b,c)
 v=[x-y for x,y in zip(a,d)]
 return [v[0]+v[1]+4*v[3],v[2]]
def tree(b):
 c=b.turn
 z={}
 for m in list(b.legal_moves):
    b.push(m);q={}
    for v in list(b.legal_moves):
        b.push(v)
        if b.is_game_over(claim_draw=True):raise ValueError('outside static tree')
        q[v.uci()]=coeff(b,c)
        b.pop()
    assert q
    z[m.uci()]=q;b.pop()
 return z
def trace(b,line):
 c=b.turn;z=[]
 for u in ['']+line:
    if u:b.push_uci(u)
    z.append(dict(fen=b.fen(),terms=both(b,c),move=u))
 return z
def main():
 # Keep scientific CPUs free during unrelated chess matches
 pin(8)
 with Client(perturbed()) as w,Client() as a,Client(exp) as x:
    for i,t in enumerate(data('castle.json')['Janus']):
        if not t['opening'] or t['move'] not in ['a2a4','h2h4']:continue
        p=t['path'];b=board(p)
        file=f'back/{i}.json'
        if (home/file).exists():continue
        roots={}
        for k in ['A','D','E']:
            c=a if k=='A' else x
            if k!='A':c.set(Model=9 if k=='D' else 10)
            roots[k]={}
            for m in ['']+[t['move']]+t['alts']:
                r=query(c,p,'depth 4'+(' searchmoves '+m if m else ''))
                roots[k][m or 'free']=[r,trace(b.copy(),r['iters'][-1]['pv'])]
        z=tree(b)
        sweep={}
        for k in range(13):
            w.set(Model=k,Tactical=0)
            r=query(w,p,'depth 2')
            v={m:min(a+k*d for a,d in replies.values()) for m,replies in z.items()}
            assert r['iters'][-1]['score']==max(v.values())==v[r['move']]
            w.set(Tactical=4)
            live=query(w,p,'depth 4')
            if k==8:assert live['move']==t['move']
            sweep[k]=dict(reduced=r,values=v,live=live)
        write(file,dict(roots=roots,sweep=sweep,tree=z))
        print(i,flush=True)
if __name__=='__main__':main()
