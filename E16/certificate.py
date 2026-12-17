from student import *
from separate import space,rows,buy,proximity
def mod(X,p=1000000007):
 # independent elimination by columns
 u=[list(t) for t in X];j=0
 for x in range(len(u[0])):
    v=next((i for i in range(j,len(u)) if u[i][x]%p),None)
    if v is None:continue
    u[v],u[j]=u[j],u[v]
    q=pow(u[j][x],-1,p)
    for i in range(j+1,len(u)):
        r=u[i][x]*q%p
        if r:u[i]=[(a-b*r)%p for a,b in zip(u[i],u[j])]
    j+=1
 return j
def info(x):
 z=space(x)
 assert z['rank']==mod(x)
 assert z['rank']+len(z['null'])==len(x[0])
 return dict(**z,density=[sum(i!=0 for i in c) for c in zip(*x)],distance=proximity(x))
def samples():
 out={}
 for a in ['R','T','a','b','c']:
    old=a.isupper()
    data=[read(f'label/{i:04}.json') for i in read('training/selection.json')[a]] if old else data16(a)
    cut=lambda row:row[1:17]
    F=[cut(r['F']) for r in data];B=[cut(r['B']) for r in data]
    z=out[a]=dict(F=info(F),B=info(B))
    assert set([5,7,8])<=set(z['F']['zeros'])
    if old:continue
    both=[r for r in rows16(a)[:250] if r['ok'] and r['broad'].get('ok')]
    for k in ['F','B']:
        z['Q'+k]=info([cut(r[k]) for r in both])
        z['B'+k]=info([cut(r['broad'][k]) for r in both])
    menu=[(sum(q['ms'] for q in r['old']),[r['slot'],'B'],cut(r['B'])) for r in data]
    menu+=[(r['broad']['ms'],[r['slot'],'broad'],cut(r['broad']['F'])) for r in both]
    z['buy'],z['after']=buy(F,menu)
    for _,(i,k),direction,value in z['buy']:
        v=[a0+b for a0,b in zip(prior,[0]+direction+[0])]
        assert all(abs(x-y)<=2*r for x,y,r in zip(prior,v,radius))
        assert all(dot(v,r['F'])==dot(prior,r['F']) for r in data)
        row=rows16(a)[i]
        x=row['B'] if k=='B' else row['broad']['F']
        assert dot(v,x)-dot(prior,x)==value
    print(a,[(k,z[k]['rank']) for k in ['F','B','BF','BB']],z['buy'])
 save('certificate.json',out)
def independent(b,c):
 k=len(b.pieces(3,c));p=[s%8 for s in b.pieces(1,c)]
 return [int(k>1),sum(max(0,p.count(f)-1) for f in range(8)),sum(not ({f-1,f+1}&set(p)) for f in p)]
def challenge():
 count=hits=0;features=[];mixed=[]
 for r in book16('dev'):
    b=board(r['moves']);c=b.turn
    base0=[independent(b,s) for s in (c,not c)]
    def f(m):
        a=b.copy(stack=False);a.push(m)
        # previously unprovided statistic, the squared file counts and rank sum
        return [sum(sum(s%8==j for s in a.pieces(1,c))**2 for j in range(8)),sum(s//8 for s in a.pieces(1,c))]
    def comparisons(L):return zip(L,L[1:])
    moves=sorted(b.legal_moves,key=str)
    quiet=[m for m in moves if not b.is_capture(m) and not m.promotion]
    features+=list(rows(quiet,f,comparisons));mixed+=list(rows(moves,f,comparisons))
    for m in moves:
        a=b.copy(stack=False);a.push(m)
        obs=[independent(a,s) for s in (c,not c)]
        if m in quiet:
            assert obs==base0;count+=1
        elif obs!=base0:hits+=1
 assert info(features)['rank']==1 and info(mixed)['rank']==2
 save('challenge.json',dict(n=count,exceptions=hits,quiet=info(features),all=info(mixed)))
def finite():
 sys.path.insert(0,str(base/'E2'))
 from infer import projection
 results={}
 for k in ['A','B','T']:
    y=json.load(open(base/'E2'/(k+'.input')))
    n=len(y).bit_length()-1
    def edges(t):
        for j in range(n):
            for x,v in enumerate(t):
                u=x^(1<<j)
                if x<u and t[u]!=v:yield x,u
    X=list(rows(y,lambda i:[(i>>j)&1 for j in range(n)],edges))
    z=space(X);keys,trace,cost=projection(y)
    assert sorted(set(range(n))-set(z['zeros']))==sorted(keys)
    # Independent sufficiency by all masked inputs
    mask=sum(1<<j for j in keys)
    assert all(y[i&mask]==v for i,v in enumerate(y))
    results[k]=[len(y),len(X),cost,mask,z]
 save('transfer.json',results)
if __name__=='__main__':
 pin(0)
 for fn in sys.argv[1:]:globals()[fn]()
