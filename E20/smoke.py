"""Disposable end-to-end check, old development items only."""
from formats import *
from common import teacher,label
from build20 import neural
import chess.pgn,io
def train(folder,rows):
 t=O/'train.exe';build('E20/train.cpp',t)
 data=folder/'rows.bin';data.write_bytes(b''.join(structrow(board(u),a['cp']) for u,a in rows))
 vals=sp.check_output([t,data,data,'2241','32','1',str(len(rows)),'2','8','0.002','0.02',folder/'test'],text=True)
 print(vals,flush=True)
 raw=folder/'test-2.raw'
 assert len(vals.splitlines())==2
 m=folder/'test.jn'
 id=export(raw,m)
 return m,id
def main():
 p=R/'smoke'
 p.mkdir(exist_ok=True)
 book=obj('../E19/books/dev.json')['records_selected'][:32]
 if (p/'queries.json').exists():rows=obj('smoke/queries.json')
 else:
    with teacher() as e:rows=[[z['moves'],label(e,board(z['moves']),1800)] for z in book]
    put('smoke/queries.json',rows)
 d=O/'smoke';d.mkdir(exist_ok=True)
 m,id=train(d,rows)
 exe=neural(32,1)
 proof={}
 with NeuralClient(exe,m) as c:
    for u,_ in rows:
        b=board(u)
        q=ask(c,u,'depth 2');v=q['iters'][-1]
        for j in v['pv']:b.push_uci(j)
        s=Model(m).run(b)[0]*(-1 if len(v['pv'])%2 else 1)
        if v['kind']=='cp' and not b.is_game_over(claim_draw=True):assert v['score']==s
        proof[' '.join(u)]=sig(q)
 put('smoke/model.jn',m.read_bytes())
 put('smoke/search.json',proof)
 cfg=dict(manager=FC.relative_to(root).as_posix(),players=[
    dict(name='Janus',cmd=exe.relative_to(root).as_posix(),args=['args='+str(m)+' '+id]),
    dict(name='Control',cmd=H.relative_to(root).as_posix(),args=['option.Model=15'])],
    book='E19/books/dev.json',cpus='2',seed=203,slice=[0,1],concurrency=1,limits=['tc=0.25+0.003'])
 put('smoke/config2.json',cfg)
 match.run(cfg,p/'play2')
 validate_play()
def validate_play():
 p=R/'smoke/play2'
 paths=list(p.rglob('games.pgn'));assert len(paths)==1
 with paths[0].open() as f:
    for i in range(2):
        g=chess.pgn.read_game(f)
        assert g and not g.errors and g.headers['Result']!='*'
        assert g.headers['White']==['Janus','Control'][i]
        b=chess.Board()
        for m in g.mainline_moves():assert b.is_legal(m);b.push(m)
        assert b.result(claim_draw=True)==g.headers['Result'],g.headers
        print(i,g.headers['Result'],b.ply(),b.fen())
    assert not chess.pgn.read_game(f)
 print('PASS end to end')
if __name__=='__main__':main()
