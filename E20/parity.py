"""Scalar, vector, state, Python and engine witnesses."""
from validation import *
from formats import material,NeuralClient
import array
def compile_checks():
 for portable in [False,True]:
    build('E20/parity.cpp',O/('parityP.exe' if portable else 'parity.exe'),'-lbcrypt',portable=portable)
def corpus(n=120):
 examples=[]
 def add(pos,*path):
    b=chess.Board(pos) if pos else chess.Board()
    assert b.is_valid(),b
    for u in path:b.push_uci(u)
    examples.append((pos+'|'+' '.join(path),b))
    return b
 for ch in 'nbrq':
    for u in ['a7a8','a7b8']:
        add('1rk5/P7/8/8/8/8/3K4/8 w - - 0 1',u+ch)
    for u in ['a2a1','a2b1']:
        add('8/3k4/8/8/8/8/p7/1RK5 b - - 0 1',u+ch)
 add('',*('g1f3 g8f6 f3g1 f6g8 '.split()*40))
 for color in ['w','b']:
    for t in ['c','g']:
        k='1' if color=='w' else '8'
        add('r3k2r/8/8/8/8/8/8/R3K2R '+color+' KQkq - 0 1','e'+k+t+k)
 add('','e2e4','a7a5','e4e5','d7d5','e5d6')
 add('','a2a4','e7e5','a4a5','e5e4','d2d4','e4d3')
 add('6k1/8/8/8/8/8/3K4/6R1 b - - 0 1','g8h8')
 add('6k1/8/8/8/8/8/3K4/7R w - - 0 1','d2c2','g8f8','c2c3')
 add('4k3/pppppppp/8/8/8/8/QQQQQQQQ/4K3 w - - 0 1')
 for fen in ['r3k2r/8/8/8/8/8/8/R3K2R','7k/8/8/2p1P3/8/8/8/R3K3']:
    add(fen+' w - - 0 1');add(fen+' b - - 0 1')
 for path in ['e2e4 e7e5 g1f3 b8c6','g1f3 b8c6 e2e4 e7e5']:
    add('',*path.split())
 for z in obj('../E19/books/dev.json')['records_selected'][:n]:
    add('',*z['moves'])
 rng=random.Random(204671)
 for it in range(n//3):
    b=chess.Board()
    for j in range(40+it%85):
        moves=list(b.legal_moves)
        if not moves:break
        b.push(rng.choice(moves))
    add('',*[m.uci() for m in b.move_stack])
 return examples
def static_test(a,path,allmoves=False,exe=None):
 x=Model(path)
 data='\n'.join(s for s,b in a)+'\n'
 out=[]
 for p in ([exe] if exe else [O/'parity.exe',O/'parityP.exe']):
    r=sp.run([p,str(x.w),str(x.b),path]+(['all'] if allmoves else []),input=data,capture_output=True,text=True)
    assert r.returncode==0,(r.returncode,r.stderr[-500:])
    out.append(r.stdout)
    summary=list(map(int,r.stderr.split()))
 assert len(set(out))==1 and len(out[0].splitlines())==len(a)
 for (s,b),z in zip(a,out[0].splitlines()):
    v,u=x.run(b)
    assert list(map(int,z.split()))==[v,material(b)*(1 if b.turn else -1),*u[0],*u[1]],s
 return dict(inputs=len(a),checks=summary[0],edges=summary[1],refresh=summary[2],edits=summary[3:],hash=hashlib.sha256(out[0].encode()).hexdigest())
def disposable():
 pin(0)
 compile_checks()
 a=corpus()
 v=static_test(a,R/'smoke/model.jn',True)
 print(v,flush=True)
 put('checks/smokeparity.json',v)
if __name__=='__main__':disposable()
