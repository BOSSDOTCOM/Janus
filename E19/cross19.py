from probe19 import *
def vice(b):
 path=base/'out/vice.exe';assert sha(path)=='322f11c27f9a15082496cdae7e7e98f8d8b9db9c63cbc543f8d46df3502aaabf'
 t=now()
 with chess.engine.SimpleEngine.popen_uci(str(path),timeout=10) as e:
    v=e.analyse(b,chess.engine.Limit(depth=5))
    q=v['score'].relative
    return dict(mover=q.score(mate_score=10000),mate=q.mate(),depth=v['depth'],pv=[m.uci() for m in v['pv']],id=e.id,ms=1000*(now()-t))
if __name__=='__main__':
 pin(10)
 r=read19('case75.json')['screen'];out={}
 with teacher() as e:
    for m in r['moves']:
        p=r['path']+[m];b=board(p)
        row=out[m]=dict(vice=vice(b),replies={})
        for u in ['c5b4','f6f5','f8g7','b8c6','c8d7']:
            row['replies'][u]=dict(black=assess(e,b,u,1200000),white=assess(e,board(p+[u]),None,1200000))
        row['free']=assess(e,b,None,1200000)
 save19('cross.json',out)
