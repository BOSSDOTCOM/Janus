"""Explicit counterexamples to weakened cache checks and incomplete information deletion."""
from lib import *
from verify14 import ref14
from features import both
pin(10)
def address(w,b):
 return ((w+3*b)*0x9e3779b97f4a7c15%(1<<64))>>57
def pawns(t):
 v=[x-y for x,y in zip(*both(t,True))]
 return v[2]*6+29*v[7]-13*v[8]-10*v[9]+7*v[10]-3*v[12]+100*(len(t.pieces(1,True))-len(t.pieces(1,False)))
def history():
 for r in book('pilot'):
    b=chess.Board()
    for m in r['moves']:
        b.push_uci(m);yield b.copy()
cache={};bad=[];leak=[]
for b in history():
 a,d=[b.pieces_mask(1,t) for t in [True,False]]
 i=address(a,d)
 if i in cache:
    c=cache[i]
    if pawns(b)!=pawns(c) and abs(pawns(b)-pawns(c))>30:
        bad.append((c,b,i,pawns(c),pawns(b)))
 cache[i]=b
 x,y=both(b,b.turn)
 if x[16]!=y[16]:leak.append((b,x[16]-y[16]))
assert bad and leak
c,b,i,old,new=bad[0]
samples=[w for u,v,*_ in bad for w in (u,v,u)] +[q for q,_ in leak]
for f in ('safe','bench'):
 r=sp.run([f'out/e14/{f}.exe'],input=''.join(q.fen()+'\n' for q in samples),text=True,capture_output=True,check=True)
 assert len(samples)==len(r.stdout.splitlines())
 for q,row in zip(samples,r.stdout.splitlines()):
    assert ref14(q)==list(map(int,row.split()))
save('attacks.json',dict(collisions=len(bad),slot=i,prior=c.fen(),incoming=b.fen(),old=old,new=new,
                          leaks=len(leak),example=leak[0][0].fen(),pressureError=-leak[0][1]))
print('adversarial queries',len(samples),'per build')
