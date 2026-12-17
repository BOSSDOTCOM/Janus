from quality import *
def ci(x):
 rng=random.Random(1313)
 z=sorted(sum(rng.choices(x,k=len(x)))/len(x) for _ in range(20000))
 return [st.mean(x),z[249],z[19749]]
def decision():
 result={}
 for arm in ['test','rep']:
    for n in [12000,40000]:
        z=summarize(arm,n,False)
        for k in z:
            def contrast(ref):return ci([b-a for b,a in zip(z[ref]['loss'],z[k]['loss'])])
            mode=k[1:]
            if k[0]=='D' or (k[0] in 'EFG' and mode=='time' and n==40000):
                z[k]['overA']=contrast('A'+mode);z[k]['overD']=contrast('D'+mode);z[k]['overC']=contrast('C'+mode)
        write(f'{arm}{n}.json',z)
        print(arm,n,'gain',z['Dtime']['overA'],'overC',z['Dtime']['overC'])
        if n==40000:
            for k,l in z.items():
                print(k,*[round(l[t],3) for t in ['gap','ms','d','changed','agree','severe','flips']])
            for k in 'EFG':print(k,z[k+'time']['overD'])
            dif=[b-a for b,a in zip(z['Atime']['loss'],z['Dtime']['loss'])]
            print('extremes',min(dif),dif.index(min(dif)),max(dif),dif.index(max(dif)),sum(d>0 for d in dif),sum(d<0 for d in dif))
            result[arm]=dict(win=dif.index(max(dif)),loss=dif.index(min(dif)),effects=dif,omit=[st.mean(sorted(dif)[:-1]),st.mean(sorted(dif)[1:])])
 write('effects.json',result)
def contest():
 out={}
 for path in sorted((home/'games').iterdir()):
    a,g=gameset(path)
    a['interval']=ci([st.mean(t) for t in a['pairs']])
    a['color']=[st.mean(t['score'] for t in g if (t['white']=='Janus')==flag) for flag in [True,False]]
    a['plies']=sum(len(t['moves']) for t in g)
    if path.name=='clone':assert all(t['moves']==v['moves'] for t,v in zip(g[::2],g[1::2]))
    print(path.name,a['wdl'],a['penta'],a['interval'],a['color'],a['leaveFamily'],a['ends'])
    out[path.name]=a
 x=out['outsideA'];y=out['outsideD']
 assert x['indices']==y['indices']
 print('external change',ci([st.mean(a)-st.mean(b) for a,b in zip(y['pairs'],x['pairs'])]))
 write('tournaments.json',out)
if __name__=='__main__':
 if 'decision' in sys.argv:decision()
 if 'contest' in sys.argv:contest()
