"""Compare templated compiled scoring with sets, and search with fresh-state replays."""
from build15 import *
from verify import corpus
from verify14 import extra
def check():
 weights=read('weights.json'); models=list(weights)
 boards=list(corpus())+list(extra())
 fens=''.join(b.fen()+'\n' for b in boards)
 expected=[]
 for b in boards:
    x=facts(b,b.turn)
    expected.append([clip(dot(weights[k],x)) for k in models])
 for f in ('checkma','checkDC'):
    result=sp.run([out/(f+'.exe')],input=fens,capture_output=True,text=True,check=True)
    rows=result.stdout.splitlines();assert len(rows)==len(boards)
    for i,row in enumerate(rows):assert list(map(int,row.split()))==expected[i],(f,i,row,expected[i])
 print('verified static native + portable',len(boards),len(models),flush=True)
 paths=[t['moves'] for t in sample('pilot')[20:32]]
 def sweep(c):
    seq=[]
    for path in paths:
        for k in ['depth 3','nodes 25000']:
            q=query(c,path,k);seq.append(sig(q))
            if k=='depth 3':
                pv=last(q);b=board(path)
                leaf=b.copy()
                for u in pv['pv']:leaf.push_uci(u)
                if pv['kind']=='cp' and not leaf.is_game_over(claim_draw=True):
                    assert clip(dot(w,view(b,pv)))==pv['score'],(name,path,pv)
        c.send('go infinite');c.send('stop');c.until('bestmove')
    assert sig(query(c,paths[0],'depth 3'))==seq[0]
    return seq
 observed={}
 for name,w in weights.items():
    with Client(here/'bin'/(name+'.exe')) as a,Client(out/name/'portable.exe') as b:
        observed[name]=sweep(a)
        assert sweep(b)==observed[name]
    print('UCI identity',name,sha(here/'bin'/(name+'.exe')),flush=True)
 name='Parent';w=prior
 with Client(command('H')) as c:
    activate(c,'H');assert sweep(c)==observed[name]
 for i,j in itertools.combinations(models,2):
    if weights[i]!=weights[j]:assert observed[i]!=observed[j],(i,j)
 put('witness.json',observed)
if __name__=='__main__':check()
