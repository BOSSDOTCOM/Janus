from common import *
def bootstrap(x):
 rng=random.Random(1307)
 values=sorted(sum(rng.choices(x,k=len(x)))/len(x) for _ in range(10000))
 return [values[249],values[9749]]
def summarize(arm,n,echo=True):
 scans=[json.loads(p.read_text()) for p in sorted((home/'scan'/arm).glob('*.json'),key=lambda p:int(p.stem))]
 assert len(scans)==dict(dev=54,test=64,rep=50)[arm]
 summary={}
 for k in 'ABCDEFGqt':
    for mode in (['time'] if k in 'qt' else ['d','time','n']):
        loss=[];ms=[];depth=[];nodes=[];agree=[];changed=[];severe=[];flips=0
        for s in scans:
            v=s['labels'][str(n)]
            def score(m):return v['forced'][m]['cp']
            best=max(map(score,v['forced']))
            moves=[]
            for j in (['t','r'] if mode=='time' else [mode]):
                a=s['tests']['A'][j]
                z=s['alt']['12' if k=='q' else '15'] if k in 'qt' else s['tests'][k][j]
                moves.append(z['move'])
                ms.append(z['wall']);depth.append(z['iters'][-1]['d']);nodes.append(z['iters'][-1]['n'])
                agree.append(v['free']['pv'][0]==moves[-1]);changed.append(a['move']!=moves[-1]);severe.append(best-score(moves[-1])>=200)
            flips+=len(set(moves))>1
            loss.append(st.mean(min(500,best-score(m)) for m in moves))
        summary[k+mode]=r=dict(loss=loss,gap=st.mean(loss),ms=st.mean(ms),d=st.mean(depth),completed=st.mean(nodes),agree=st.mean(agree),changed=st.mean(changed),severe=st.mean(severe),flips=flips)
        if echo:print(arm,n,k+mode,*[round(x,3) for x in list(r.values())[1:]])
 return summary
if __name__=='__main__':
 for arm in sys.argv[1:]:
    for n in ([8000] if arm=='dev' else [12000,40000]):
        z=summarize(arm,n)
        write(f'{arm}{n}.json',z)
