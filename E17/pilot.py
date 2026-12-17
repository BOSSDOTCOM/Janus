from core import *
def lane(j):
 pin(2+2*j)
 t=now()
 with ExitStack() as s,teacher() as e:
    h=open17(s,'H')
    for i in range(30+j,150,3):
        path=f'pilot/{i}.json'
        if (root17/path).exists():continue
        r=collect.screen(h,book17('pilot')[i])
        if r['reason']=='ok':
            b=board(r['path'])
            r['tiers']={}
            for n in [4000,12000,60000]:
                start=now()
                v=[assess(e,b,m,n) for m in r['moves']]
                r['tiers'][str(n)]=[(now()-start)*1000,v]
        put(path,r)
 print('lane',j,now()-t)
if __name__=='__main__':
 if len(sys.argv)>1:lane(int(sys.argv[1]))
 else:
    parallel16([__file__],3)
    rows=[read17(f'pilot/{i}.json') for i in range(30,150)]
    z=[r for r in rows if 'tiers' in r]
    print('n screen',len(z),st.mean(r['ms'] for r in rows))
    for n in [4000,12000,60000]:
        x=[r['tiers'][str(n)][0] for r in z]
        print(n,st.mean(x),max(x),sum((r['tiers'][str(n)][1][0]['cp']-r['tiers'][str(n)][1][1]['cp'])*(r['tiers']['60000'][1][0]['cp']-r['tiers']['60000'][1][1]['cp'])<0 for r in z))
