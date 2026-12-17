from deploy import *
import itertools
from verify import corpus
from verify14 import extra
def verify():
 models=rd('models.json')
 src=cc.out
 src.mkdir(parents=True,exist_ok=True)
 cc.witness(models)
 boards=list(corpus())+list(extra())
 fens=''.join(b.fen()+'\n' for b in boards)
 expected=[]
 for b in boards:
    x=facts(b,b.turn)
    expected.append([clip(dot(w,x)) for w in models.values()])
 for f in ['checkma','checkDC']:
    result=sp.run([src/(f+'.exe')],input=fens,capture_output=True,text=True,check=True)
    assert [list(map(int,line.split())) for line in result.stdout.splitlines()]==expected
 print('verified cpp signed static',len(boards),len(models),flush=True)
 paths=[q['moves'] for q in book17('pilot')[:10]]
 signatures={}
 def sweep(c):
    result=[]
    for path in paths:
        for k in ('depth 3','nodes 15000'):
            q=query(c,path,k);result.append(sig(q))
            if k=='depth 3':
                leaf=board(path+last(q)['pv'])
                if last(q)['kind']=='cp' and not leaf.is_game_over(claim_draw=True):
                    assert dot(w,facts(leaf,board(path).turn))==last(q)['score']
        c.send('go infinite');c.send('stop');c.until('bestmove')
    assert sig(query(c,paths[0],'depth 3'))==result[0]
    return result
 for m,w in models.items():
    with Client(player18(m)) as c,Client(src/m/'portable.exe') as p:
        u=sweep(c);v=sweep(p);assert u==v
    signatures[m]=u
 digests={x:sha(player18(x)) for x in models}
 for x,y in itertools.combinations(signatures,2):
    same=models[x]+[0]*(21-len(models[x]))==models[y]+[0]*(21-len(models[y]))
    assert same==(digests[x]==digests[y]),(x,y)
    if signatures[x]==signatures[y] and not same:raise AssertionError((x,y,'increase witnesses'))
    if same:print('zero padding alias',x,y)
 write18('aliases.json',{x:next(y for y in models if signatures[x]==signatures[y]) for x in models})
 write18('signatures.json',signatures);print('native portable search pass',len(signatures))
if __name__=='__main__':verify()
