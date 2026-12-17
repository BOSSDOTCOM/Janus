from common16 import *
def difference(x):return [u-v for u,v in zip(*x)]
def branch(c,path,m,w):
 start=time.perf_counter()
 q=query(c,path,'depth 3 searchmoves '+m)
 z=last(q);assert z['d']==3 and q['move']==m==z['pv'][0]
 b=board(path);side=b.turn
 for u in z['pv']:b.push_uci(u)
 x=facts(b,side)
 static=(z['kind']=='cp' and abs(z['score'])<26000 and not (b.is_game_over() or b.is_repetition(3) or b.is_fifty_moves()))
 if static:assert dot(w,x)==z['score'],(m,z,dot(w,x))
 return dict(it=z,x=x if static else None,ms=(time.perf_counter()-start)*1000)
def select(c,path,broad=False):
 if not broad:return pair(c,board(path),path)
 a=query(c,path,'depth 3')
 ms=sorted(m.uci() for m in board(path).legal_moves if m.uci()!=a['move'])
 return [a,query(c,path,'depth 3 searchmoves '+' '.join(ms))]
def screen(c,z,broad=False):
 t=time.perf_counter()
 path=z['moves'];b=board(path)
 r=dict(game=z['game'],path=path)
 def finish(reason):
    return dict(r,reason=reason,ms=1000*(time.perf_counter()-t))
 if b.is_check():return finish('check')
 a=select(c,path,broad);r['select']=[last(q) for q in a];moves=[q['move'] for q in a]
 if any(b.parse_uci(m).promotion or (not broad and b.is_capture(b.parse_uci(m))) for m in moves):return finish('nonquiet')
 if any(last(q)['kind']!='cp' or last(q)['d']!=3 for q in a):return finish('mate')
 gap=last(a[0])['score']-last(a[1])['score']
 if gap>150:return finish('gap')
 assert gap>=0
 v=[branch(c,path,m,prior) for m in moves]
 r.update(moves=moves,old=v,gap=gap)
 assert [q['it']['score'] for q in v]==[last(q)['score'] for q in a]
 if not all(q['x'] for q in v):return finish('nonstatic')
 raw=[child(b,m) for m in moves];direct=difference(raw)
 if abs(direct[0])>330:return finish('material')
 r.update(F=direct,B=difference([q['x'] for q in v]),capture=any(b.is_capture(b.parse_uci(m)) for m in moves))
 return finish('ok')
def truth(e,row):
 b=board(row['path']);t=time.perf_counter()
 labs=[[assess(e,b,m,n) for m in row['moves']] for n in [12000,60000]]
 lo,hi=[u['cp']-v['cp'] for u,v in labs]
 ok=abs(hi)>=12 and hi*lo>0 and not any(t['mate']!=None for y in labs for t in y)
 return dict(lab=labs,labelms=1000*(time.perf_counter()-t),target=max(-125,min(125,hi)),ok=ok)
def lane(a,j):
 pin(2*j+2)
 dev=a=='dev'
 needed=20 if dev else 200
 extra=0 if dev or a=='policy' else 8
 limit=needed+extra
 s=0
 with ExitStack() as stack,teacher() as e:
    c=client('H',stack)
    for i,z in enumerate(book16(a)):
        if i%5!=j:continue
        f=f'lessons/{a}/{i:04}.json'
        if not (loc/f).exists():
            row=screen(c,z)
            if row['reason']=='ok':
                row.update(truth(e,row));row['slot']=s*5+j
                if s<50 and a!='policy':
                    broad=screen(c,z,True)
                    if broad['reason']=='ok':
                        broad['shared']=broad['moves']==row['moves']
                        broad.update({k:row[k] for k in ['lab','target','labelms','ok']} if broad['shared'] else truth(e,broad))
                    row['broad']=broad
            save(f,row)
        else:row=load(f)
        if row['reason']=='ok':s+=1
        if s==limit:break
 assert s==limit,(a,j,s)
def allrows(a):
 return [json.loads(p.read_bytes()) for p in sorted((loc/'lessons'/a).glob('*.json'))]
def rows16(a):
 r=sorted([q for q in allrows(a) if q['reason']=='ok'],key=lambda t:t['slot'])
 assert [q['slot'] for q in r]==list(range(len(r)))
 return r
def fit(rows,mode='B',initial=prior,steps=10):
 X=[r[mode] for r in rows if r['ok']]
 w=initial[:]
 e=[r['target']-dot(w,r[mode]) for r in rows if r['ok']]
 cols=list(zip(*X))
 trace=[]
 for _ in range(steps):
    for j,r in enumerate(radius):
        if not r:continue
        lam=(45/r)**2
        col=cols[j]
        dx=round((dot(e,col)+lam*(prior[j]-w[j]))/(dot(col,col)+lam))
        dx=max(prior[j]-2*r,min(prior[j]+2*r,w[j]+dx))-w[j]
        if dx:
            w[j]+=dx;e=[a-b*dx for a,b in zip(e,col)]
    trace.append(w[:])
 return w
def initial(a):
 t=allrows(a);r=rows16(a)[:1000];x=[v for v in r if v['ok']]
 w=fit(x,steps=3)
 assert fit(x)==fit(x,initial=w,steps=7)
 print(a,len(t),len(x),sum(v['ms'] for v in t),sum(v['labelms'] for v in r),sum(u['ms'] for v in x for u in v['old']),w,flush=True)
 save('partial/'+a+'.json',w)
if __name__=='__main__':
 if sys.argv[1]=='lane':lane(sys.argv[2],int(sys.argv[3]))
 else:
    for a in sys.argv[1:]:
        if a.startswith('='):initial(a[1:])
        else:parallel16([__file__,'lane',a]);initial(a)
