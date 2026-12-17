from student import *
from make16 import cc
from verify import corpus
from verify14 import extra
def verify():
 models={**partials(['policy',*'abc']),**load('models.json')}
 src=cc.out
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
 paths=[q['moves'] for q in book16('dev')[:10]]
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
    with Client(player(m)) as c,Client(src/m/'portable.exe') as p:
        u=sweep(c);v=sweep(p);assert u==v
    signatures[m]=u
 for x,y in itertools.combinations(signatures,2):
    if models[x]!=models[y]:assert signatures[x]!=signatures[y],(x,y)
 save('signatures.json',signatures);print('native portable search pass',len(signatures))
if __name__=='__main__':verify()
