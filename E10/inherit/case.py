"""Trace the first subsequent differing move after the D5 test-arm counterexample."""
from run import *
sys.path.insert(0,str(Path('../../E9/checks').resolve()))
from deep import chess
ident='0e277d662d1d65c3'
def move(k):
    k=int(k)
    return chess.Move(k//512,k//8%64,k%8+1 if k%8 else None)
def play(seq):
    b=chess.Board()
    for u in moves.split():b.push_uci(u)
    label=[]
    for s in seq.split('.'):
        if not s:continue
        m=move(s)
        assert b.is_legal(m)
        label.append(b.san(m))
        b.push(m)
    return b,' '.join(label)
moves=dict(game_rows('test'))[ident]
with tempfile.TemporaryDirectory() as t:
    target=Path(t)/'hook.h'
    make(target)
    hit='if(mask&2)std::memcpy(state.killers,z.killers,sizeof(z.killers));'
    trial='trail[p]=static_cast<unsigned short>(k);'
    src=target.read_text()
    assert src.count(hit)==src.count(trial)==1
    target.write_text(src.replace(hit,hit+"""
                      if(mask==2||mask==32)
                          std::cerr<<"killer "<<mask<<' '<<state.killers[p][0]<<' '<<state.killers[p][1]<<'\\n';
""").replace(trial,trial+"""
            if(found&&(mask==2||mask==32)){
                std::cerr<<mask<<' '<<count<<' '<<p<<' '<<d<<' '<<i<<' '<<k<<' '<<list[i].score<<' ';
                for(int t=0;t<=p;t++)std::cerr<<trail[t]<<'.';
                std::cerr<<'\\n';
            }
"""))
    exe=Path(t)/'case.exe'
    sp.run(['clang++','-std=c++20','-march=native','-O3','-I../../engine','-I'+t,'intervene.cpp','-o',exe],check=True)
    x=sp.run([exe,'5'],capture_output=True,text=True,input=ident+' '+moves+'\n',check=True)
    expected=[r for r in csv.DictReader(open('traces/test5.csv')) if r['game']==ident]
    assert list(csv.DictReader(x.stdout.splitlines()))==expected
    r=next(r for r in expected if r['mask']=='-1')
    b,seq=play(r['path'])
    print(ident,b.fen(),seq,'recomputed',b.san(move(r['line'].strip('.'))))
    logs=x.stderr.splitlines()
    for s in logs:
        if s.startswith('killer'):
            _,kind,a,b=s.split()
            print('killer keys',kind,move(a),move(b))
    h=[s.split() for s in logs if s.startswith('32 ')]
    z=[s.split() for s in logs if s.startswith('2 ')]
    for i,(a,b) in enumerate(zip(h,z)):
        if a[5]!=b[5]:
            assert a[1:5]==b[1:5]
            for v in [a,b]:
                board,path=play(v[-1])
                print('prior attempts',i,'mask',v[0],'visited',v[1],'ply',v[2],'depth',v[3],'index',v[4],'key',v[5],'ranking',v[6],path)
            break
    else:raise AssertionError('missing differing choice')
