from common16 import *
def pilot(j):
 pin(j*2+2)
 with ExitStack() as s,teacher() as e:
    c=clients(s,['H','K','C'])
    for i,z in enumerate(book16('dev')):
        f=f'preview/{i:03}.json'
        if j!=i%5 or (loc/f).exists():continue
        q={m:query(c[m],z['moves'],'movetime 20') for m in 'HKC'}
        labels=forced(e,board(z['moves']),[r['move'] for r in q.values()],[60000])
        save(f,dict(q=q,labels=labels))
if __name__=='__main__':
 if len(sys.argv)>1:pilot(int(sys.argv[1]))
 else:
    parallel16([__file__])
    x=[]
    for i in range(120):
        r=load(f'preview/{i:03}.json');v=r['labels']['60000']['forced']
        a,b,c=[min(300,max(u['cp'] for u in v.values())-v[r['q'][m]['move']]['cp']) for m in 'HKC']
        x.append([b-a,c-a])
    for d in zip(*x):print(st.mean(d),st.stdev(d))
