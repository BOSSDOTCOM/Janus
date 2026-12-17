from lib import *
from verify import corpus
from features import both
pin(4)
def extra():
 rng=random.Random(1477)
 for _ in range(50):
    b=chess.Board()
    for j in range(140):
        if b.is_game_over():break
        b.push(rng.choice(list(b.legal_moves)))
        yield b.copy(stack=False)
        if j%6==0:yield b.mirror()
 for path in [['g1f3','g8f6','f3g1','f6g8']*35,['b1c3','b8c6','g1f3','g8f6'],['g1f3','g8f6','b1c3','b8c6']]:
    yield board(path)
def ref14(b):
 x=[v-w for v,w in zip(*both(b,b.turn))]
 a,r,p,n=x[:4]
 k=a+2*r+6*p+5*n
 terms=[v*w for v,w in zip(x,[1,2,6,5,18,2,28,29,-13,-10,7,26,-3,-16,-6,-3,-1,0])]
 d=sum(terms)
 return [max(-26000,min(26000,y)) for y in [a+r+8*p+4*n,a+2*r+4*p+9*n,d,k,k,d,d]+[d-sum(terms[i:j]) for i,j in [(7,11),(13,17),(4,7),(11,13)]]]
if __name__=='__main__':
 boards=list(corpus())+list(extra())
 expect=list(map(ref14,boards))
 for f in ['bench','safe']:
    r=sp.run([f'out/e14/{f}.exe'],input=''.join(b.fen()+'\n' for b in boards),text=True,capture_output=True,check=True)
    raw=r.stdout.splitlines()
    assert len(raw)==len(expect)
    for b,x,y in zip(boards,expect,raw):assert x==list(map(int,y.split())),(b.fen(),x,y)
    print(f,len(raw),'pass',r.stderr.splitlines()[0])
    if 'record' in sys.argv:(root14/(f+'.log')).write_bytes(r.stderr.encode())
 for f in ['new','align','scalar']:
    with Client(base/f'out/e14/{f}.exe') as c,Client(binary('D')) as d:
        for i,t in enumerate(book('pilot')[:16]):
            for limit in ['depth 4','nodes '+str(30000+i)]:
                c.set(Diagnostics='true');d.set(Model=9,Diagnostics='true')
                def sig(cl):
                    z=query(cl,t['moves'],limit)
                    for a in z['iters']:del a['ms']
                    return [z[k] for k in ['move','iters','total','evals','hits']]
                a=sig(d)
                for m in ['H','X','Local','K','Tax']:
                    use(c,m)
                    r=sig(c)
                    if m=='K':k=r
                    else:assert r==(k if m=='Tax' else a),(m,r,a)
            c.send('position startpos');c.send('go infinite');c.send('stop');c.until('bestmove')
    print(f,'search pass')
