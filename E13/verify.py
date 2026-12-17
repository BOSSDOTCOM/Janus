from features import *
def corpus():
 for t in data('train.json')['records_selected']:
    b=chess.Board()
    for u in t['moves']:b.push_uci(u);yield b.copy()
 for t in data('castle.json')['Janus']:
    b=board(t['path'])
    yield b
    for u in t['alts']+[t['move']]:
        b.push_uci(u);yield b.copy();b.pop()
 for fen in ['4k3/P7/8/8/8/8/8/4K3 w - - 0 1','4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1','r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1','4k3/8/8/8/8/8/QQQQQQQQ/4K3 w - - 0 1']:
    b=chess.Board(fen)
    if not b.is_valid():b.turn=not b.turn
    assert b.is_valid()
    yield b.copy()
    for m in list(b.legal_moves):b.push(m);yield b.copy();b.pop()
def ref(b):
 t=both(b,b.turn);x=[a-c for a,c in zip(*t)]
 y=[x[0]+sum(f*w for j,(f,w) in enumerate(zip(x[1:4],[1,8,4])) if i>>j&1) for i in range(8)]
 y+=[predict(t,m) for m in list(models.values())[1:]]
 def extra(r):return -(r[17]-3)*(6*r[13]+2*r[14]+r[15])-4*(r[14]-1)*(r[16]-1)
 return y+[y[9]+extra(t[0])-extra(t[1])]
models=data('models.json')
if __name__=='__main__':
 pin(4)
 boards=list(corpus())
 expected=[ref(b) for b in boards]
 for portable in [False,True]:
    args=['-DCORE_PORTABLE'] if portable else ['-march=native']
    sp.run(['clang++','-std=c++20','-O3','-DMODEL_READY','-Iout/e13','-Iengine/v01','-IE13',*args,'E13/verify.cpp','-o','out/e13/v.exe'],check=True)
    v=sp.run(['out/e13/v.exe'],input=''.join(b.fen()+'\n' for b in boards),text=True,capture_output=True,check=True)
    out=[list(map(int,r.split())) for r in v.stdout.splitlines()]
    assert len(expected)==len(out)
    for i,(a,b) in enumerate(zip(expected,out)):assert a==b,(boards[i].fen(),a,b)
    print('static pass',len(out),'portable',portable)
    print(v.stderr)
    with Client(exp.with_name('portable.exe') if portable else exp) as e:
        for i in range(7,13):
            e.set(Model=i)
            for p in data('dev.json')['records_selected'][:6]:
                z=[]
                for n in [0,1,4092]:
                    e.set(Entries=n)
                    r=query(e,p['moves'],'depth 4')
                    z.append(r['iters'][-1]['score'])
                assert len(set(z))==1
            e.send('go infinite\nstop');assert e.until('bestmove')[-1]!='bestmove 0000'
    print('memory and interruption pass')
